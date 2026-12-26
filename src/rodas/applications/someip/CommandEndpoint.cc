// SPDX-License-Identifier: LGPL-3.0-or-later
#include "inet/applications/base/ApplicationBase.h"
#include "inet/common/IProtocolRegistrationListener.h"
#include "inet/common/ModuleAccess.h"
#include "inet/common/ProtocolTag_m.h"
#include "inet/transportlayer/contract/udp/UdpSocket.h"
#include "rodas/linklayer/can/common/CanProtocol.h"
#include "rodas/linklayer/can/common/CanTag_m.h"
#include "rodas/applications/automotive/Wire.h"

namespace inet::someip {

// Carry both the sample number and sampling time through the second bus.
// Observe every delivery, including duplicates.
class CommandEndpoint : public ApplicationBase, public UdpSocket::ICallback
{
    UdpSocket udp;
    bool wired = false;
    opp_component_ptr<cModule> relay;

    void initialize(int stage) override
    {
        ApplicationBase::initialize(stage);
        if (stage == INITSTAGE_LOCAL)
            wired = par("canBus");
        if (stage == INITSTAGE_APPLICATION_LAYER && wired)
            registerProtocol(can::protocol, gate("socketOut"), gate("socketIn"));
    }

    void handleStartOperation(LifecycleOperation *) override
    {
        if (!wired) {
            udp.setOutputGate(gate("socketOut"));
            udp.setCallback(this);
            udp.bind(30503);
            if (!par("relay").stdstringValue().empty())
                relay = getModuleFromPar<cModule>(par("relay"), this);
        }
    }

    void accept(Packet *packet)
    {
        std::unique_ptr<Packet> owned(packet);
        auto bytes = packet->peekDataAsBytes()->getBytes();
        if (bytes.size() != 8)
            return;
        auto id = automotive::wire::read(bytes, 0, 4);
        auto age = simTime() - SimTime(automotive::wire::read(bytes, 4, 4), SIMTIME_US);
        emit(registerSignal("actuated"), long(id));
        emit(registerSignal("delay"), age);
        if (age > par("deadline"))
            emit(registerSignal("late"), long(id));
    }

    void handleMessageWhenUp(cMessage *msg) override
    {
        if (!wired) {
            udp.processMessage(msg);
            return;
        }
        auto packet = check_and_cast<Packet *>(msg);
        if (msg->arrivedOn("localIn")) {
            auto req = packet->addTag<can::CanReq>();
            req->setFrameFormat(can::CAN_CBFF);
            req->setCanId(par("canId"));
            req->setDlc(8);
            auto dispatch = packet->addTag<DispatchProtocolReq>();
            dispatch->setProtocol(&can::protocol);
            dispatch->setServicePrimitive(SP_REQUEST);
            packet->addTag<PacketProtocolTag>()->setProtocol(&can::protocol);
            send(packet, "socketOut");
        }
        else if (auto ind = packet->findTag<can::CanInd>(); ind && ind->getCanId() == par("canId").intValue())
            accept(packet);
        else
            delete packet;
    }

    void socketDataArrived(UdpSocket *, Packet *packet) override
    {
        if (relay) {
            sendDirect(new Packet("Command", packet->peekDataAsBytes()), relay->gate("localIn"));
            delete packet;
        }
        else
            accept(packet);
    }

    void socketClosed(UdpSocket *) override {}
    void socketErrorArrived(UdpSocket *, Indication *error) override { delete error; }
    void handleStopOperation(LifecycleOperation *) override { if (!wired) udp.close(); }
    void handleCrashOperation(LifecycleOperation *) override { if (!wired) udp.destroy(); }
};

Define_Module(CommandEndpoint);

} // namespace inet::someip
