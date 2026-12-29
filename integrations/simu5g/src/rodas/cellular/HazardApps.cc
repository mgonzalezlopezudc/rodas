// SPDX-License-Identifier: LGPL-3.0-or-later

#include <cmath>
#include <map>
#include <memory>

#include "inet/common/ModuleAccess.h"
#include "inet/common/packet/Packet.h"
#include "inet/networklayer/common/L3AddressResolver.h"
#include "inet/networklayer/common/L3AddressTag_m.h"
#include "inet/common/packet/chunk/BytesChunk.h"
#include "inet/transportlayer/contract/udp/UdpSocket.h"
#include "rodas/applications/its/DenmService.h"
#include "rodas/networklayer/geonetworking/ItsPosition.h"

namespace inet {

class HazardUdpBase : public cSimpleModule, public UdpSocket::ICallback
{
  protected:
    UdpSocket socket;
    int numInitStages() const override { return NUM_INIT_STAGES; }
    void initialize(int stage) override
    {
        if (stage == INITSTAGE_LOCAL) {
            socket.setOutputGate(gate("socketOut"));
            socket.setCallback(this);
        }
        else if (stage == INITSTAGE_APPLICATION_LAYER)
            socket.bind(par("localPort"));
    }
    void handleMessage(cMessage *msg) override { socket.processMessage(msg); }
    void socketErrorArrived(UdpSocket *, Indication *indication) override { delete indication; }
    void socketClosed(UdpSocket *) override {}
    void sendPayload(Packet *packet)
    {
        const char *destination = par("destAddress");
        if (!*destination) {
            delete packet;
            throw cRuntimeError("destAddress must be configured for sending");
        }
        socket.sendTo(packet, L3AddressResolver().resolve(destination), par("destPort"));
    }
};

class HazardApp : public HazardUdpBase, public cListener
{
    opp_component_ptr<DenmService> source;
    opp_component_ptr<DenmService> receiver;
    opp_component_ptr<cModule> cam;
    simtime_t lastPeer = -1;

    using Receipt = std::vector<uint8_t>;
    std::map<Receipt, Packet *> pending;
    std::string receiptPeer;

    // Private application receipt, in network order. A previous version of
    // the same action must never suppress a more recent warning.
    static Receipt version(Packet *packet)
    {
        const auto report = its::Denm::decode(packet->peekDataAsBytes()->getBytes());
        Receipt bytes;
        auto append = [&](uint64_t value, int width) {
            for (int i = width - 1; i >= 0; --i)
                bytes.push_back(static_cast<uint8_t>(value >> (8 * i)));
        };
        append(report.actionId.stationId, 4);
        append(report.actionId.sequenceNumber, 2);
        append(report.referenceTime, 8);
        return bytes;
    }

    void trace(const Packet *packet) const
    {
        if (!par("tracePayload").boolValue())
            return;
        static const char digits[] = "0123456789abcdef";
        std::string hex;
        const auto data = packet->peekDataAsBytes();
        for (auto byte : data->getBytes()) {
            hex += digits[byte >> 4];
            hex += digits[byte & 15];
        }
        EV_INFO << "cellularDENM payload=" << hex << endl;
    }

  protected:
    void initialize(int stage) override
    {
        HazardUdpBase::initialize(stage);
        if (stage == INITSTAGE_APPLICATION_LAYER) {
            receiptPeer = par("receiptPeer").stdstringValue();
            if (!receiptPeer.empty() && (par("receiptTimeout").doubleValue() <= 0 ||
                    (par("sender").boolValue() && !par("subscribeSubmissions").boolValue())))
                throw cRuntimeError("Receipt mode needs a positive timeout and a mirrored sender");
            auto service = getModuleFromPar<DenmService>(par("denmModule"), this);
            if (!par("peerCamModule").stdstringValue().empty()) {
                auto peer = par("peerStationId").intValue();
                if (!par("sender").boolValue() || !par("subscribeSubmissions").boolValue() ||
                    peer < 0 || peer > UINT32_MAX || par("maxPeerSilence").doubleValue() <= 0)
                    throw cRuntimeError("Adaptive mirroring requires a subscribed sender, peer ID and positive silence bound");
                cam = getModuleFromPar<cModule>(par("peerCamModule"), this);
                cam->subscribe("camReceived", this);
            }
            if (par("sender").boolValue()) {
                source = service;
                if (par("subscribeSubmissions").boolValue())
                    source->subscribe("denmSubmitted", this);
            }
            else {
                receiver = service;
                receiver->subscribe("denmReceived", this);
            }
        }
    }
    void handleMessage(cMessage *message) override
    {
        if (message->isSelfMessage()) {
            auto backup = check_and_cast<Packet *>(message);
            pending.erase(version(backup));
            emit(registerSignal("mirrorSelected"), 1L);
            trace(backup);
            sendPayload(backup);
            emit(registerSignal("hazardSent"), 1L);
        }
        else if (message->arrivedOn("in")) {
            if (!source || par("subscribeSubmissions").boolValue() || message->getSenderModule() != source)
                throw cRuntimeError("Unexpected direct DENM source");
            auto packet = check_and_cast<Packet *>(message);
            trace(packet);
            sendPayload(packet);
            emit(registerSignal("hazardSent"), 1L);
        }
        else
            HazardUdpBase::handleMessage(message);
    }
    void receiveSignal(cComponent *origin, simsignal_t, cObject *value, cObject *) override
    {
        Enter_Method_Silent();
        auto packet = check_and_cast<Packet *>(value);
        if (origin == receiver) {
            // The local injection is a direct message. A BTP delivery has a different sender.
            bool cellular = packet->getSenderModule() == this;
            emit(registerSignal("cellularAccepted"), long(cellular));
            if (!cellular && !receiptPeer.empty()) {
                auto receipt = new Packet("denmReceipt", makeShared<BytesChunk>(version(packet)));
                socket.sendTo(receipt, L3AddressResolver().resolve(receiptPeer.c_str()), par("destPort"));
                emit(registerSignal("receiptSent"), 1L);
            }
            return;
        }
        if (origin == cam) {
            const auto report = its::Cam::decode(packet->peekDataAsBytes()->getBytes());
            if (report.stationId == par("peerStationId").intValue())
                lastPeer = simTime();
            return;
        }
        // A recently heard peer is evidence of a reverse link only. The one-way
        // outage scenario exposes the consequence of assuming reciprocity.
        bool mirror = !cam || lastPeer < SIMTIME_ZERO || simTime() - lastPeer > SimTime(par("maxPeerSilence"));
        if (lastPeer >= SIMTIME_ZERO)
            emit(registerSignal("peerSilence"), simTime() - lastPeer);
        if (!mirror && !receiptPeer.empty()) {
            auto [entry, inserted] = pending.emplace(version(packet), nullptr);
            if (inserted) {
                entry->second = new Packet("cellularDENM", packet->peekData());
                scheduleAfter(par("receiptTimeout"), entry->second);
            }
            return;
        }
        emit(registerSignal("mirrorSelected"), long(mirror));
        if (!mirror)
            return;
        trace(packet);
        // Forward only the facilities payload, not the GeoNetworking tags.
        sendPayload(new Packet("cellularDENM", packet->peekData()));
        emit(registerSignal("hazardSent"), 1L);
    }
    void socketDataArrived(UdpSocket *, Packet *packet) override
    {
        std::unique_ptr<Packet> owned(packet);
        if (source && !receiptPeer.empty() && packet->getDataLength() == B(14) &&
                packet->getTag<L3AddressInd>()->getSrcAddress() == L3AddressResolver().resolve(receiptPeer.c_str())) {
            auto entry = pending.find(packet->peekDataAsBytes()->getBytes());
            if (entry != pending.end()) {
                cancelAndDelete(entry->second);
                pending.erase(entry);
                emit(registerSignal("receiptMatched"), 1L);
                emit(registerSignal("mirrorSelected"), 0L);
            }
        }
        else if (receiver) {
            trace(packet);
            auto payload = new Packet("cellularDENM", packet->peekData());
            sendDirect(payload, receiver, "sidelinkIn");
            emit(registerSignal("hazardReceived"), 1L);
        }
    }
  public:
    ~HazardApp() override
    {
        for (auto& entry : pending)
            cancelAndDelete(entry.second);
        if (cam)
            cam->unsubscribe("camReceived", this);
        if (receiver)
            receiver->unsubscribe("denmReceived", this);
        if (source && source->isSubscribed("denmSubmitted", this))
            source->unsubscribe("denmSubmitted", this);
    }
};
Define_Module(HazardApp);

class HazardRelay : public HazardUdpBase
{
    opp_component_ptr<ItsPosition> recipientPosition;
    bool relevant(Packet *packet)
    {
        if (simTime() >= par("outageStart") && simTime() < par("outageEnd")) {
            emit(registerSignal("outageDrop"), 1L);
            return false;
        }
        try {
            const auto denm = its::Denm::decode(packet->peekDataAsBytes()->getBytes());
            const int64_t epoch = par("epochMilliseconds").intValue();
            if (denm.detectionTime + 1000LL * denm.validityDuration <= epoch + simTime().inUnit(SIMTIME_MS))
                return false;
            if (!recipientPosition)
                return true;
            const auto& p = denm.eventPosition;
            if (std::abs(static_cast<int64_t>(p.latitude)) > 900000000LL || std::abs(static_cast<int64_t>(p.longitude)) > 1800000000LL)
                return false;
            // Use the same geographic transform as the receiving vehicle.
            const auto event = recipientPosition->toScene(GeoCoord(deg(p.latitude * 1e-7), deg(p.longitude * 1e-7), m(0)));
            const auto offset = event - recipientPosition->sample().scenePosition;
            return std::hypot(offset.x, offset.y) <= par("relevanceRadius").doubleValue();
        }
        catch (const cRuntimeError& error) {
            EV_WARN << "Dropping invalid cellular DENM: " << error.what() << endl;
            return false;
        }
    }
  protected:
    void initialize(int stage) override
    {
        HazardUdpBase::initialize(stage);
        if (stage == INITSTAGE_LOCAL) {
            if (par("outageStart").doubleValue() < 0 || par("outageEnd").doubleValue() < par("outageStart").doubleValue())
                throw cRuntimeError("Invalid relay outage interval");
            if (par("processingDelay").doubleValue() < 0 || par("epochMilliseconds").intValue() < 0 || par("relevanceRadius").doubleValue() < 0)
                throw cRuntimeError("Relay delay, epoch and relevance radius must be nonnegative");
            if (!par("recipientPositionModule").stdstringValue().empty())
                recipientPosition = getModuleFromPar<ItsPosition>(par("recipientPositionModule"), this);
        }
    }
    void handleMessage(cMessage *message) override
    {
        if (message->isSelfMessage()) {
            auto packet = check_and_cast<Packet *>(message);
            if (relevant(packet)) {
                sendPayload(packet);
                emit(registerSignal("hazardRelayed"), 1L);
            }
            else
                delete packet;
        }
        else
            HazardUdpBase::handleMessage(message);
    }
    void socketDataArrived(UdpSocket *, Packet *packet) override
    {
        std::unique_ptr<Packet> owned(packet);
        emit(registerSignal("hazardAtRelay"), 1L);
        if (relevant(packet)) {
            auto copy = new Packet("relayedDENM", packet->peekData());
            scheduleAfter(par("processingDelay"), copy);
        }
    }
};
Define_Module(HazardRelay);

} // namespace inet
