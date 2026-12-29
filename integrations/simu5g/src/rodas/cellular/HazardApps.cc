// SPDX-License-Identifier: LGPL-3.0-or-later

#include <cmath>
#include <memory>

#include "inet/common/ModuleAccess.h"
#include "inet/common/packet/Packet.h"
#include "inet/networklayer/common/L3AddressResolver.h"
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
  protected:
    void initialize(int stage) override
    {
        HazardUdpBase::initialize(stage);
        if (stage == INITSTAGE_APPLICATION_LAYER) {
            auto service = getModuleFromPar<DenmService>(par("denmModule"), this);
            if (par("sender").boolValue()) {
                source = service;
                if (par("subscribeSubmissions").boolValue())
                    source->subscribe("denmSubmitted", this);
            }
            else {
                receiver = service;
            }
        }
    }
    void handleMessage(cMessage *message) override
    {
        if (message->arrivedOn("in")) {
            if (!source || par("subscribeSubmissions").boolValue() || message->getSenderModule() != source)
                throw cRuntimeError("Unexpected direct DENM source");
            sendPayload(check_and_cast<Packet *>(message));
            emit(registerSignal("hazardSent"), 1L);
        }
        else
            HazardUdpBase::handleMessage(message);
    }
    void receiveSignal(cComponent *, simsignal_t, cObject *value, cObject *) override
    {
        Enter_Method_Silent();
        auto packet = check_and_cast<Packet *>(value);
        // Forward only the facilities payload, not the GeoNetworking tags.
        sendPayload(new Packet("cellularDENM", packet->peekData()));
        emit(registerSignal("hazardSent"), 1L);
    }
    void socketDataArrived(UdpSocket *, Packet *packet) override
    {
        std::unique_ptr<Packet> owned(packet);
        if (receiver) {
            auto payload = new Packet("cellularDENM", packet->peekData());
            sendDirect(payload, receiver, "sidelinkIn");
            emit(registerSignal("hazardReceived"), 1L);
        }
    }
  public:
    ~HazardApp() override
    {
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
