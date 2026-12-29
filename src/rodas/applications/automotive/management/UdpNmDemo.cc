// SPDX-License-Identifier: LGPL-3.0-or-later
#include "rodas/applications/automotive/management/UdpNmDemo.h"
#include "inet/common/packet/Packet.h"
#include "inet/common/ModuleAccess.h"
#include "inet/networklayer/common/NetworkInterface.h"
#include "inet/networklayer/contract/IInterfaceTable.h"
#include "inet/common/packet/chunk/BytesChunk.h"
#include "inet/networklayer/common/L3AddressResolver.h"
#include "inet/networklayer/common/L3AddressTag_m.h"
#include "inet/transportlayer/common/L4PortTag_m.h"
namespace inet::can {
Define_Module(UdpNmDemo);
UdpNmDemo::~UdpNmDemo()
{
    for (auto timer : {cycle, release, timeout, repeatEnd, sleep, repeatRequest})
        cancelAndDelete(timer);
}
void UdpNmDemo::initialize(int stage) {
    ApplicationBase::initialize(stage);
    if (stage == INITSTAGE_LOCAL) {
        nm.configure(*this);
        if (nm.enabled()) {
            for (auto parameter : {"cycleTime", "repeatTime", "holdTime", "timeoutTime", "waitSleepTime"})
                if (par(parameter).doubleValue() <= 0)
                    throw cRuntimeError("Expected positive %s", parameter);
            repeatEnd = new cMessage("repeatEnd");
            sleep = new cMessage("sleep");
            repeatRequest = new cMessage("repeatRequest");
        }
        client = par("client"); cycle = new cMessage("cycle"); release = new cMessage("release"); timeout = new cMessage("timeout");
    }
}
void UdpNmDemo::handleStartOperation(LifecycleOperation *) {
    if (nm.enabled()) {
        changeState(BUS_SLEEP);
        simtime_t at = par("repeatRequestAt");
        if (at >= simTime())
            scheduleAt(at, repeatRequest);
    }
    peer = L3AddressResolver().resolve(par("peer"));
    socket.setOutputGate(gate("socketOut")); socket.setCallback(this); socket.bind(par("port"));
    if (peer.isMulticast()) {
        if (!nm.enabled()) throw cRuntimeError("Multicast requires the eight-byte NM profile");
        auto name = par("multicastInterface").stringValue();
        auto interface = L3AddressResolver().interfaceTableOf(getContainingNode(this))->findInterfaceByName(name);
        if (!interface) throw cRuntimeError("Unknown multicast interface %s", name);
        socket.setMulticastOutputInterface(interface->getInterfaceId());
        socket.setMulticastLoop(false);
        socket.joinMulticastGroup(peer, interface->getInterfaceId());
    }
}
void UdpNmDemo::stop()
{
    for (auto timer : {cycle, release, timeout, repeatEnd, sleep, repeatRequest})
        if (timer)
            cancelEvent(timer);
    active = false;
}

void UdpNmDemo::changeState(State next)
{
    state = next;
    if (next != REPEAT)
        nm.repeatRequest = false;
    if (next == READY_SLEEP || next == PREPARE_SLEEP || next == BUS_SLEEP)
        cancelEvent(cycle);
    if (next == PREPARE_SLEEP || next == BUS_SLEEP)
        nm.activeWakeup = false;
    emit(registerSignal("udpState"), long(state));
}

void UdpNmDemo::enterRepeat()
{
    cancelEvent(sleep);
    changeState(REPEAT);
    rescheduleAfter(par("repeatTime"), repeatEnd);
    rescheduleAfter(par("timeoutTime"), timeout);
    rescheduleAt(simTime(), cycle); // Zero message cycle offset in this profile.
}

void UdpNmDemo::handleNmTimer(cMessage *msg)
{
    if (msg == cycle) {
        auto packet = new Packet("UdpNm", makeShared<BytesChunk>(nm.encode()));
        socket.sendTo(packet, peer, par("port"));
        emit(registerSignal("udpSent"), long(nm.nodeId));
        // Like CanNmDemo, this endpoint observes submission, not TX confirmation.
        rescheduleAfter(par("timeoutTime"), timeout);
        scheduleAfter(par("cycleTime"), cycle);
    }
    else if (msg == repeatRequest) {
        if (state == NORMAL || state == READY_SLEEP) {
            nm.repeatRequest = true;
            enterRepeat();
        }
    }
    else if (msg == repeatEnd)
        changeState(active ? NORMAL : READY_SLEEP);
    else if (msg == release) {
        active = false;
        if (state == NORMAL)
            changeState(READY_SLEEP);
    }
    else if (msg == timeout) {
        if (state == READY_SLEEP) {
            changeState(PREPARE_SLEEP);
            scheduleAfter(par("waitSleepTime"), sleep);
        }
        else
            scheduleAfter(par("timeoutTime"), timeout);
    }
    else if (msg == sleep)
        changeState(BUS_SLEEP);
}
void UdpNmDemo::handleStopOperation(LifecycleOperation *) { stop(); if (peer.isMulticast()) socket.leaveMulticastGroup(peer); socket.close(); }
void UdpNmDemo::handleCrashOperation(LifecycleOperation *) { stop(); if (peer.isMulticast()) socket.leaveMulticastGroup(peer); socket.destroy(); }
void UdpNmDemo::transmit(uint8_t kind) {
    auto packet = new Packet("udpNm", makeShared<BytesChunk>(std::vector<uint8_t>{kind, 42}));
    socket.sendTo(packet, peer, par("port"));
    emit(registerSignal("udpSent"), long(kind));
}
void UdpNmDemo::request() {
    Enter_Method("request");
    if (!client || active) throw cRuntimeError("UDP request while busy");
    if (nm.enabled()) {
        active = true;
        if (state == BUS_SLEEP || state == PREPARE_SLEEP) {
            nm.activeWakeup = true;
            enterRepeat();
        }
        else if (state == READY_SLEEP) {
            changeState(NORMAL);
            scheduleAt(simTime(), cycle);
        }
        scheduleAfter(par("holdTime"), release);
        return;
    }
    active = true; requestedAt = simTime(); emit(registerSignal("udpState"), 1L);
    transmit(1); transmit(2);
    scheduleAfter(par("cycleTime"), cycle); scheduleAfter(par("holdTime"), release);
}
void UdpNmDemo::handleMessageWhenUp(cMessage *msg) {
    if (nm.enabled() && msg->isSelfMessage())
        handleNmTimer(msg);
    else if (msg == cycle) { if (active) { transmit(1); scheduleAfter(par("cycleTime"), cycle); } }
    else if (msg == release || msg == timeout) { stop(); emit(registerSignal("udpState"), 0L); }
    else socket.processMessage(msg);
}
void UdpNmDemo::socketDataArrived(UdpSocket *, Packet *packet) {
    auto data = packet->peekDataAsBytes()->getBytes();
    if (nm.enabled()) {
        if ((peer.isMulticast() ? packet->getTag<L3AddressInd>()->getDestAddress() == peer :
             packet->getTag<L3AddressInd>()->getSrcAddress() == peer) &&
            packet->getTag<L4PortInd>()->getSrcPort() == par("port").intValue() && nm.relevant(data)) {
            if (state == BUS_SLEEP || state == PREPARE_SLEEP ||
                (nm.detectNodes && (state == NORMAL || state == READY_SLEEP) && (data[1] & 1)))
                enterRepeat();
            else
                rescheduleAfter(par("timeoutTime"), timeout);
        }
    }
    else if (data.size() == 2 && data[1] == 42) {
        if (data[0] == 1 && !client) {
            if (!active) { active = true; emit(registerSignal("udpState"), 1L); }
            cancelEvent(timeout); scheduleAfter(par("timeoutTime"), timeout);
        }
        else if (data[0] == 2 && !client && active) transmit(3);
        else if (data[0] == 3 && client && active) emit(registerSignal("udpResponseDelay"), simTime() - requestedAt);
    }
    delete packet;
}
}
