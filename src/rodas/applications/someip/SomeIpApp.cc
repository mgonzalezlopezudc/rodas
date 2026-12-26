//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#include <map>
#include <memory>

#include "inet/applications/base/ApplicationBase.h"
#include "rodas/applications/someip/SomeIpMessage.h"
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

namespace inet::someip {

class SomeIpApp : public ApplicationBase, public UdpSocket::ICallback
{
  private:
    UdpSocket discoverySocket;
    UdpSocket methodSocket;
    int closingSockets = 0;
    bool provider = false;
    int discoveryPort = 0;
    int localPort = 0;
    L3Address peer;
    int methodPort = 0;
    SomeIpMessage settings;
    struct DiscoverySession {
        uint16_t sequence = 0;
        bool reboot = true;
    };
    std::map<L3Address, DiscoverySession> discoverySessions;
    L3Address group;
    Ipv4Address endpoint;
    int repetitions = -1; // Initial wait precedes transmission zero.
    std::map<cMessage *, L3Address> pendingOffers;
    uint16_t rpcSession = 0;
    simtime_t requestedAt;
    cMessage *discoveryTimer = nullptr;
    cMessage *expireTimer = nullptr;
    cMessage *timeoutTimer = nullptr;
    const simsignal_t availableSignal = registerSignal("serviceAvailable");
    const simsignal_t roundTripSignal = registerSignal("rpcRoundTripTime");
    const simsignal_t timeoutSignal = registerSignal("rpcTimeout");

    uint32_t readPositive(const char *name, uint32_t maximum)
    {
        auto value = par(name).intValue();
        if (value <= 0 || value > maximum)
            throw cRuntimeError("Expected %s between 1 and %u", name, maximum);
        return value;
    }

    void transmit(UdpSocket& socket, const char *name, const SomeIpMessage& message, const L3Address& address, int port)
    {
        auto packet = new Packet(name);
        packet->insertAtBack(makeShared<BytesChunk>(message.encode()));
        emit(packetSentSignal, packet);
        socket.sendTo(packet, address, port);
    }

    void sendDiscovery(const L3Address& address, Ipv4Address endpoint = Ipv4Address())
    {
        // Keep separate SD histories for multicast and each unicast peer.
        auto& session = discoverySessions[group.isUnspecified() ? L3Address(Ipv4Address()) : address];
        if (++session.sequence == 0) {
            session.sequence = 1;
            session.reboot = false;
        }
        auto message = settings;
        message.kind = provider ? SomeIpMessage::OFFER : SomeIpMessage::FIND;
        message.session = session.sequence;
        message.reboot = session.reboot;
        message.endpoint = endpoint;
        message.port = localPort;
        transmit(discoverySocket, provider ? "OfferService" : "FindService", message, address, discoveryPort);
    }

    void callMethod(int port)
    {
        methodPort = port;
        auto request = settings;
        request.kind = SomeIpMessage::REQUEST;
        if (++rpcSession == 0)
            rpcSession = 1;
        request.session = rpcSession;
        requestedAt = simTime();
        transmit(methodSocket, "SOME-IP-request", request, peer, methodPort);
        scheduleAfter(par("rpcTimeout"), timeoutTimer);
    }

    void startDiscovery()
    {
        repetitions = -1;
        peer = L3Address();
        simtime_t delay = par("startDelay");
        if (delay < SIMTIME_ZERO)
            throw cRuntimeError("Expected nonnegative start delay");
        scheduleAfter(delay, discoveryTimer);
    }

    void scheduleNextMulticast()
    {
        cancelEvent(discoveryTimer);
        if (repetitions < par("repetitionsMax").intValue())
            scheduleAfter(SimTime(par("findInterval")) * (int64_t(1) << repetitions), discoveryTimer);
        else if (provider && SimTime(par("cyclicOfferDelay")) > SIMTIME_ZERO)
            scheduleAfter(par("cyclicOfferDelay"), discoveryTimer);
    }

    void processDiscovery(const SomeIpMessage& message, const L3Address& source, const L3Address& destination)
    {
        bool multicastMode = !group.isUnspecified();
        // PRS_SOMEIPSD_00825 allows any instance in a Find. Offers still
        // identify a concrete instance, including replies to wildcard Finds.
        const bool anyInstance = provider && message.kind == SomeIpMessage::FIND && message.instance == 0xFFFF;
        if ((!anyInstance && message.instance != settings.instance) ||
                source.isUnspecified() || source.isMulticast() || source.isBroadcast() ||
                (destination.isMulticast() && destination != group) || (multicastMode && !message.unicast))
            return;
        if (provider && message.kind == SomeIpMessage::FIND) {
            if (multicastMode && repetitions < 0)
                return;
            if (destination.isMulticast()) {
                simtime_t delay = par("responseDelay");
                if (delay < SIMTIME_ZERO)
                    throw cRuntimeError("Expected nonnegative multicast response delay");
                auto timer = new cMessage("unicastOffer");
                pendingOffers.emplace(timer, source);
                scheduleAfter(delay, timer);
            }
            else {
                sendDiscovery(source, destination.toIpv4());
                if (multicastMode)
                    scheduleNextMulticast();
            }
        }
        else if (!provider && message.kind == SomeIpMessage::OFFER && source.toIpv4() == message.endpoint) {
            if (!multicastMode && (source != peer || !discoveryTimer->isScheduled()))
                return;
            // A matching Offer can arrive even after the last multicast Find.
            // Refresh only the selected endpoint without issuing another RPC.
            if (expireTimer->isScheduled()) {
                if (source == peer && message.port == methodPort)
                    rescheduleAfter(SimTime(message.ttl, SIMTIME_S), expireTimer);
                return;
            }
            peer = source;
            cancelEvent(discoveryTimer);
            scheduleAfter(SimTime(message.ttl, SIMTIME_S), expireTimer);
            emit(availableSignal, true);
            callMethod(message.port);
        }
    }

    void processMethod(SomeIpMessage& message, const L3Address& source, int port)
    {
        if (message.method != settings.method)
            return;
        if (provider && message.kind == SomeIpMessage::REQUEST && !par("suppressResponse").boolValue()) {
            message.kind = SomeIpMessage::RESPONSE;
            transmit(methodSocket, "SOME-IP-response", message, source, port);
        }
        else if (!provider && message.kind == SomeIpMessage::RESPONSE && timeoutTimer->isScheduled() &&
                 source == peer && port == methodPort && message.session == rpcSession &&
                 message.client == settings.client && message.argument == settings.argument)
        {
            cancelEvent(timeoutTimer);
            emit(roundTripSignal, simTime() - requestedAt);
        }
    }

    void clearPendingOffers()
    {
        for (auto& offer : pendingOffers)
            cancelAndDelete(offer.first);
        pendingOffers.clear();
    }

    void cancelTimers()
    {
        clearPendingOffers();
        cancelEvent(discoveryTimer);
        cancelEvent(timeoutTimer);
        if (expireTimer->isScheduled()) {
            cancelEvent(expireTimer);
            emit(availableSignal, false);
        }
    }

  protected:
    virtual void initialize(int stage) override
    {
        ApplicationBase::initialize(stage);
        if (stage == INITSTAGE_LOCAL) {
            provider = par("provider");
            discoveryPort = readPositive("discoveryPort", 65535);
            localPort = readPositive("localPort", 65535);
            settings.service = readPositive("serviceId", 0xFFFD);
            settings.instance = readPositive("instanceId", 0xFFFE);
            settings.method = readPositive("methodId", 0x7FFE);
            settings.client = readPositive("clientId", 65535);
            settings.ttl = readPositive("ttlSeconds", 0xFFFFFE);
            auto argument = par("argument").intValue();
            if (argument < 0 || argument > UINT32_MAX || localPort == discoveryPort)
                throw cRuntimeError("SOME/IP requires a uint32 argument and distinct discovery and method ports");
            settings.argument = argument;
            if (SimTime(par("findInterval")) <= SIMTIME_ZERO || SimTime(par("rpcTimeout")) <= SIMTIME_ZERO)
                throw cRuntimeError("Expected positive discovery and RPC timer intervals");
            L3Address address;
            if (address.tryParse(par("discoveryAddress").stringValue()) && address.getType() == L3Address::IPv4 && address.isMulticast()) {
                group = address;
                auto max = par("repetitionsMax").intValue();
                if (max < 0 || max > 31 || SimTime(par("cyclicOfferDelay")) < SIMTIME_ZERO)
                    throw cRuntimeError("Expected 0..31 repetitions and nonnegative cyclic Offer delay");
            }
            discoveryTimer = new cMessage("discovery");
            expireTimer = new cMessage("offerExpiry");
            timeoutTimer = new cMessage("rpcTimeout");
        }
    }

    virtual void handleStartOperation(LifecycleOperation *operation) override
    {
        for (auto socket : {&discoverySocket, &methodSocket}) {
            socket->setOutputGate(gate("socketOut"));
            socket->setCallback(this);
            socket->bind(socket == &discoverySocket ? discoveryPort : localPort);
        }
        // Keep the RPC counter across restarts so an in-flight reply to
        // the previous call cannot complete the first call after startup.
        discoverySessions.clear();
        if (!group.isUnspecified()) {
            auto node = getContainingNode(this);
            auto name = par("multicastInterface").stringValue();
            L3AddressResolver resolver;
            auto interface = resolver.interfaceTableOf(node)->findInterfaceByName(name);
            if (!interface)
                throw cRuntimeError("Unknown multicast interface %s", name);
            endpoint = resolver.addressOf(node, name, L3AddressResolver::ADDR_IPv4).toIpv4();
            discoverySocket.setMulticastOutputInterface(interface->getInterfaceId());
            discoverySocket.setMulticastLoop(false);
            discoverySocket.joinMulticastGroup(group, interface->getInterfaceId());
        }
        if (!provider || !group.isUnspecified())
            startDiscovery();
    }

    virtual void handleStopOperation(LifecycleOperation *operation) override
    {
        cancelTimers();
        // UDP socket destruction releases the socket's filter but does not
        // remove the multicast membership from the network interface.
        if (!group.isUnspecified())
            discoverySocket.leaveMulticastGroup(group);
        closingSockets = 2;
        discoverySocket.close();
        methodSocket.close();
        delayActiveOperationFinish(par("stopOperationTimeout"));
    }

    virtual void handleCrashOperation(LifecycleOperation *operation) override
    {
        cancelTimers();
        if (!group.isUnspecified() && operation->getRootModule() != getContainingNode(this))
            discoverySocket.leaveMulticastGroup(group);
        for (auto socket : {&discoverySocket, &methodSocket}) {
            if (operation->getRootModule() != getContainingNode(this))
                socket->destroy();
            socket->setCallback(nullptr);
        }
    }

    virtual void handleMessageWhenUp(cMessage *message) override
    {
        if (message == discoveryTimer && !group.isUnspecified()) {
            sendDiscovery(group, endpoint);
            if (repetitions < par("repetitionsMax").intValue())
                ++repetitions;
            scheduleNextMulticast();
        }
        else if (auto it = pendingOffers.find(message); it != pendingOffers.end()) {
            sendDiscovery(it->second, endpoint);
            pendingOffers.erase(it);
            delete message;
            scheduleNextMulticast();
        }
        else if (message == discoveryTimer) {
            peer = L3AddressResolver().resolve(par("discoveryAddress"), L3AddressResolver::ADDR_IPv4);
            if (peer.isUnspecified() || peer.isMulticast() || peer.isBroadcast())
                throw cRuntimeError("SOME/IP discovery requires an IPv4 unicast peer");
            sendDiscovery(peer);
            scheduleAfter(par("findInterval"), discoveryTimer);
        }
        else if (message == expireTimer) {
            emit(availableSignal, false);
            if (timeoutTimer->isScheduled()) {
                cancelEvent(timeoutTimer);
                emit(timeoutSignal, static_cast<long>(rpcSession));
            }
            if (group.isUnspecified())
                scheduleAt(simTime(), discoveryTimer);
            else
                startDiscovery();
        }
        else if (message == timeoutTimer)
            emit(timeoutSignal, static_cast<long>(rpcSession));
        else if (discoverySocket.belongsToSocket(message))
            discoverySocket.processMessage(message);
        else
            methodSocket.processMessage(message);
    }

    virtual void socketDataArrived(UdpSocket *socket, Packet *packet) override
    {
        std::unique_ptr<Packet> owned(packet);
        if (operationalState != State::OPERATING)
            return;
        emit(packetReceivedSignal, packet);
        const auto& addresses = packet->getTag<L3AddressInd>();
        const auto& source = addresses->getSrcAddress();
        int port = packet->getTag<L4PortInd>()->getSrcPort();
        auto size = packet->getDataLength();
        if (source.getType() != L3Address::IPv4 || (size != B(20) && size != B(44) && size != B(56)))
            return;
        SomeIpMessage message;
        if (!message.decode(packet->peekDataAsBytes()->getBytes()) || message.service != settings.service)
            return;
        if (socket == &discoverySocket && port == discoveryPort)
            processDiscovery(message, source, addresses->getDestAddress());
        else if (socket == &methodSocket)
            processMethod(message, source, port);
    }

    virtual void socketErrorArrived(UdpSocket *, Indication *indication) override
    {
        EV_WARN << "UDP error during SOME/IP transaction: " << indication->getName() << endl;
        delete indication;
    }

    virtual void socketClosed(UdpSocket *) override
    {
        if (operationalState == State::STOPPING_OPERATION && --closingSockets == 0)
            startActiveOperationExtraTimeOrFinish(par("stopOperationExtraTime"));
    }

  public:
    virtual ~SomeIpApp()
    {
        clearPendingOffers();
        cancelAndDelete(discoveryTimer);
        cancelAndDelete(expireTimer);
        cancelAndDelete(timeoutTimer);
    }
};

Define_Module(SomeIpApp);

} // namespace inet::someip
