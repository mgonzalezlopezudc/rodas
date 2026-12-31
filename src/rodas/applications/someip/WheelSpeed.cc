// SPDX-License-Identifier: LGPL-3.0-or-later
#include "inet/common/ModuleAccess.h"
#include "inet/common/Simsignals.h"
#include "inet/common/packet/Packet.h"
#include "inet/common/packet/chunk/BytesChunk.h"
#include "inet/networklayer/common/L3AddressResolver.h"
#include "inet/networklayer/common/NetworkInterface.h"
#include "inet/networklayer/contract/IInterfaceTable.h"
#include "inet/networklayer/common/L3AddressTag_m.h"
#include "inet/transportlayer/common/L4PortTag_m.h"
#include "inet/transportlayer/contract/udp/UdpSocket.h"
#include "rodas/applications/automotive/TcpEndpoint.h"
#include "rodas/applications/automotive/e2e/Protection.h"
#include "rodas/applications/someip/SomeIpMessage.h"
#include "rodas/applications/someip/SomeIpTransport.h"

namespace inet::someip {

using namespace automotive::wire;
namespace e2e = automotive::e2e;

class WheelSpeed : public automotive::TcpEndpoint, public UdpSocket::ICallback
{
    static constexpr int sdPort = 30490, dataPort = 30502, service = 0x1234, event = 0x8001;
    UdpSocket sd, data;
    L3Address discovery{"239.255.0.1"}, group{"239.255.0.2"}, peer;
    Ipv4Address local;
    bool provider = false, restarted = false, stopped = false, missedAck = false;
    std::string transport;
    std::map<Ipv4Address, simtime_t> subscribers;
    struct Session {
        uint16_t id = 0;
        bool reboot = true;
    };
    std::map<L3Address, Session> outgoing, incoming;
    simtime_t available, subscribed;
    int retries = 0;
    cMessage *offer = nullptr, *publish = nullptr, *retry = nullptr, *stop = nullptr;
    uint32_t sample = 0, latest = 0;
    uint16_t telemetrySession = 0;
    Assembler assembler{service, event};
    e2e::Stream profile{e2e::Profile::P04, 0x0a0b0c0d, 3020, 8};
    e2e::Receiver receiver{profile};

    void handleStartOperation(LifecycleOperation *) override
    {
        provider = par("provider");
        transport = par("transport").stdstringValue();
        if (transport == "tp" && !provider) {
            const auto capacity = par("tpMaxPayloadBytes").intValue();
            if (capacity < 1 || capacity > 65528)
                throw cRuntimeError("Expected tpMaxPayloadBytes in 1..65528");
            ReassemblyConfig config;
            config.maxPayloadBytes = capacity;
            config.cancelOnConflict = par("tpCancelOnConflict");
            assembler = Assembler(service, event, 2, config);
        }
        auto node = getContainingNode(this);
        auto interface = L3AddressResolver().interfaceTableOf(node)->findInterfaceByName("eth0");
        if (!interface || par("samplePeriod").doubleValue() <= 0 || par("offerInterval").doubleValue() <= 0)
            throw cRuntimeError("Expected eth0 and positive wheel and offer periods");
        local = L3AddressResolver().addressOf(node, "eth0", L3AddressResolver::ADDR_IPv4).toIpv4();
        if (!provider)
            peer = L3AddressResolver().resolve(par("peer"));
        for (auto socket : {&sd, &data}) {
            socket->setOutputGate(gate("socketOut"));
            socket->setCallback(this);
            socket->bind(socket == &sd ? sdPort : dataPort);
            socket->setMulticastOutputInterface(interface->getInterfaceId());
            socket->setMulticastLoop(false);
        }
        sd.joinMulticastGroup(discovery, interface->getInterfaceId());
        if (!provider && par("multicast"))
            data.joinMulticastGroup(group, interface->getInterfaceId());
        if (!offer) {
            offer = new cMessage("offer");
            publish = new cMessage("publish");
            retry = new cMessage("retry");
            stop = new cMessage("stop");
        }
        if (transport == "tcp")
            openTcp(dataPort, peer);
        else if (provider)
            scheduleAfter(SimTime(10, SIMTIME_MS), offer);
        if (provider)
            scheduleAfter(SimTime(25, SIMTIME_MS), publish);
        else if (par("stopAt").doubleValue() >= 0)
            scheduleAt(par("stopAt"), stop);
    }

    Session session(L3Address destination)
    {
        auto& next = outgoing[destination];
        if (!++next.id) {
            next.id = 1;
            next.reboot = false;
        }
        return next;
    }

    void sendSubscription(bool cancel)
    {
        if (stopped || simTime() >= available)
            return;
        Subscription sub{false, false, service, 1, 1, cancel ? 0u : 1u, local.getInt(), dataPort};
        auto next = session(peer);
        sub.reboot = next.reboot;
        auto bytes = sub.encode(next.id).encode();
        if (!(simTime() >= par("blockFrom") && simTime() < par("blockUntil"))) {
            sd.sendTo(new Packet("Subscribe", makeShared<BytesChunk>(bytes)), peer, sdPort);
            emit(registerSignal("subscribeSent"), long(sub.ttl));
        }
        if (cancel) {
            stopped = true;
            subscribed = simTime();
            cancelEvent(retry);
        }
        else if (retries++ < 2)
            rescheduleAfter(SimTime(50, SIMTIME_MS), retry);
    }

    void observeSession(L3Address destination, Session current)
    {
        auto previous = incoming[destination];
        if (previous.id && current.reboot && (!previous.reboot || current.id <= previous.id)) {
            subscribed = simTime();
            incoming.clear();
            emit(registerSignal("rebootDetected"), 1L);
        }
        incoming[destination] = current;
    }

    void discoveryMessage(const Frame& frame, L3Address src, L3Address dst)
    {
        SomeIpMessage msg;
        if (!provider && src == peer && dst == discovery && msg.decode(frame.encode()) &&
            msg.kind == SomeIpMessage::OFFER && msg.service == service && msg.instance == 1 &&
            msg.endpoint == peer.toIpv4() && msg.port == dataPort) {
            available = simTime() + SimTime(msg.ttl);
            retries = 0;
            sendSubscription(false);
            return;
        }
        if (dst.isMulticast() || frame.payload[8] < 6)
            return;
        auto sub = Subscription::decode(frame);
        if (sub.service != service || sub.instance != 1 || sub.group != 1)
            return;
        if (provider && !sub.ack && src.toIpv4().getInt() == sub.address && sub.port == dataPort) {
            if (!sub.ttl) {
                subscribers.erase(src.toIpv4());
                return;
            }
            bool renewal = subscribers.count(src.toIpv4());
            bool multicast = par("multicast") && !par("reject").boolValue();
            if (par("reject"))
                sub.ttl = 0;
            else
                subscribers[src.toIpv4()] = simTime() + SimTime(sub.ttl);
            if (par("dropAcks") || (renewal && par("dropFirstRenewalAck") && !missedAck)) {
                missedAck = true;
                return;
            }
            sub.ack = true;
            sub.multicast = multicast;
            sub.address = group.toIpv4().getInt();
            auto next = session(src);
            sub.reboot = next.reboot;
            auto ack = sub.encode(next.id).encode();
            sd.sendTo(new Packet("SubscriptionAck", makeShared<BytesChunk>(ack)), src, sdPort);
        }
        else if (!provider && sub.ack && src == peer && !stopped && simTime() < available) {
            if (sub.ttl && (sub.multicast != par("multicast").boolValue() ||
                (sub.multicast && (sub.address != group.toIpv4().getInt() || sub.port != dataPort))))
                return;
            cancelEvent(retry);
            subscribed = simTime() + SimTime(sub.ttl);
        }
    }

    void publishSample()
    {
        for (auto it = subscribers.begin(); it != subscribers.end(); )
            if (simTime() >= it->second)
                it = subscribers.erase(it);
            else
                ++it;
        emit(registerSignal("subscriptionCount"), long(subscribers.size()));
        ++sample;
        emit(registerSignal("sampleCreated"), long(sample));
        Frame f{service, event, 0, uint16_t(sample), 2, 0, Bytes(10)};
        put(f.payload, 0, 4, sample);
        put(f.payload, 4, 4, simTime().inUnit(SIMTIME_US));
        put(f.payload, 8, 2, 1250); // centimetres per second
        if (transport == "tcp") {
            transmit(f.encode());
            return;
        }
        std::vector<Frame> packets;
        if (transport == "tp") {
            telemetrySession = nextSessionId(telemetrySession);
            f.session = telemetrySession;
            f.payload.resize(3000);
            auto original = f.encode();
            auto unit = profile.protect(Bytes(original.begin() + 8, original.end()), uint16_t(sample - 1));
            f.payload.assign(unit.begin() + 8, unit.end());
            if (par("corrupt"))
                f.payload.back() ^= 1;
            // Keep the telemetry format independent of segmentation permission.
            if (!par("tpSegmentationEnabled")) {
                emit(registerSignal("tpRejectedBytes"), long(f.payload.size()));
                return;
            }
            packets = f.segment();
        }
        else
            packets.push_back(f);
        for (auto& frame : packets) {
            for (auto& [address, expiry] : subscribers) {
                bool multicast = par("multicast");
                data.sendTo(new Packet("WheelSpeed", makeShared<BytesChunk>(frame.encode())),
                        multicast ? group : L3Address(address), dataPort);
                if (multicast)
                    break;
            }
        }
    }

    void handleMessageWhenUp(cMessage *msg) override
    {
        if (msg == offer) {
            if (!restarted && par("restartAt").doubleValue() >= 0 && simTime() >= par("restartAt")) {
                subscribers.clear();
                outgoing.clear();
                restarted = true;
            }
            SomeIpMessage m;
            m.kind = SomeIpMessage::OFFER;
            m.service = service;
            m.instance = 1;
            auto next = session(discovery);
            m.session = next.id;
            m.reboot = next.reboot;
            m.endpoint = local;
            m.port = dataPort;
            m.ttl = 2;
            sd.sendTo(new Packet("Offer", makeShared<BytesChunk>(m.encode())), discovery, sdPort);
            scheduleAfter(par("offerInterval"), offer);
        }
        else if (msg == publish) {
            publishSample();
            scheduleAfter(par("samplePeriod"), publish);
        }
        else if (msg == retry || msg == stop)
            sendSubscription(msg == stop);
        else if (msg->isSelfMessage())
            data.sendTo(check_and_cast<Packet *>(msg), L3AddressResolver().resolve(par("actuator")), 30503);
        else if (sd.belongsToSocket(msg))
            sd.processMessage(msg);
        else if (data.belongsToSocket(msg))
            data.processMessage(msg);
        else
            tcp.processMessage(msg);
    }

    void validateHeader(const Bytes& h) override
    {
        if (read(h, 4, 4) != 18)
            throw std::invalid_argument("Invalid wheel event size");
    }

    void receiveFrame(const Bytes& bytes) override
    {
        auto f = Frame::decode(bytes);
        if (provider || f.service != service || f.method != event || f.type != 2 || f.code || f.client)
            return;
        size_t pos = transport == "tp" ? 12 : 0;
        if (f.payload.size() != (pos ? 3012 : 10))
            return;
        if (pos) {
            Bytes unit(bytes.begin() + 8, bytes.end());
            auto status = receiver.check(&unit);
            if (status != e2e::Status::OK && status != e2e::Status::OKSOMELOST)
                return;
        }
        auto id = read(f.payload, pos, 4);
        if (id <= latest)
            return;
        latest = id;
        emit(registerSignal("sampleAccepted"), long(id));
        emit(registerSignal("sampleDelay"), simTime() - SimTime(read(f.payload, pos + 4, 4), SIMTIME_US));
        if (!par("actuator").stdstringValue().empty()) {
            Bytes command(f.payload.begin() + pos, f.payload.begin() + pos + 8);
            scheduleAfter(par("processTime"), new Packet("Brake", makeShared<BytesChunk>(command)));
        }
    }

    using TcpEndpoint::socketDataArrived;
    using TcpEndpoint::socketClosed;
    void socketDataArrived(UdpSocket *socket, Packet *packet) override
    {
        std::unique_ptr<Packet> owned(packet);
        auto addresses = packet->getTag<L3AddressInd>();
        auto src = addresses->getSrcAddress();
        auto dst = addresses->getDestAddress();
        auto port = packet->getTag<L4PortInd>()->getSrcPort();
        auto bytes = packet->peekDataAsBytes()->getBytes();
        try {
            if (socket == &sd && port == sdPort) {
                auto frame = Frame::decode(bytes);
                auto entries = frame.discoveryEntries();
                // Validate the entire datagram before changing subscription state.
                for (const auto& entry : entries) {
                    if (entry.payload[8] >= 6)
                        Subscription::decode(entry);
                    else if (!SomeIpMessage{}.decode(entry.encode()))
                        throw std::invalid_argument("Invalid discovery service entry");
                }
                if (!provider && src == peer)
                    observeSession(dst, {frame.session, bool(frame.payload[0] & 0x80)});
                for (const auto& entry : entries)
                    discoveryMessage(entry, src, dst);
            }
            else if (socket == &data && port == dataPort && src == peer && simTime() < subscribed &&
                     simTime() < available && (par("multicast") ? dst == group : !dst.isMulticast())) {
                if (transport == "tp") {
                    auto complete = assembler.accept(src.toIpv4().getInt(), port, Frame::decode(bytes), simTime().inUnit(SIMTIME_MS));
                    if (complete) {
                        auto restored = complete->encode();
                        if (par("traceTpHandoff")) {
                            static constexpr char hex[] = "0123456789abcdef";
                            std::string text;
                            text.reserve(2 * restored.size());
                            for (auto byte : restored) {
                                text += hex[byte >> 4];
                                text += hex[byte & 15];
                            }
                            EV_INFO << "TP handoff " << getFullPath() << " " << text << endl;
                        }
                        receiveFrame(restored);
                    }
                }
                else
                    receiveFrame(bytes);
            }
        }
        catch (const std::invalid_argument& error) {
            EV_WARN << "Dropped datagram " << error.what() << endl;
        }
    }

    void socketErrorArrived(UdpSocket *, Indication *error) override { delete error; }
    void socketClosed(UdpSocket *) override {}
    void handleStopOperation(LifecycleOperation *) override
    {
        for (auto timer : {offer, publish, retry, stop})
            cancelEvent(timer);
        sd.close();
        data.close();
        if (connected)
            tcp.close();
    }
    void handleCrashOperation(LifecycleOperation *op) override { handleStopOperation(op); }

  public:
    ~WheelSpeed() override
    {
        for (auto timer : {offer, publish, retry, stop})
            cancelAndDelete(timer);
    }
};

Define_Module(WheelSpeed);
} // namespace inet::someip
