// SPDX-License-Identifier: LGPL-3.0-or-later
#include "rodas/applications/automotive/management/UdpNmDemo.h"
#include "inet/common/packet/Packet.h"
#include "inet/common/packet/chunk/BytesChunk.h"
#include "inet/networklayer/common/L3AddressResolver.h"
namespace inet::can {
Define_Module(UdpNmDemo);
UdpNmDemo::~UdpNmDemo() { cancelAndDelete(cycle); cancelAndDelete(release); cancelAndDelete(timeout); }
void UdpNmDemo::initialize(int stage) {
    ApplicationBase::initialize(stage);
    if (stage == INITSTAGE_LOCAL) {
        client = par("client"); cycle = new cMessage("cycle"); release = new cMessage("release"); timeout = new cMessage("timeout");
    }
}
void UdpNmDemo::handleStartOperation(LifecycleOperation *) {
    peer = L3AddressResolver().resolve(par("peer"));
    socket.setOutputGate(gate("socketOut")); socket.setCallback(this); socket.bind(par("port"));
}
void UdpNmDemo::stop() { cancelEvent(cycle); cancelEvent(release); cancelEvent(timeout); active = false; }
void UdpNmDemo::handleStopOperation(LifecycleOperation *) { stop(); socket.close(); }
void UdpNmDemo::handleCrashOperation(LifecycleOperation *) { stop(); socket.destroy(); }
void UdpNmDemo::transmit(uint8_t kind) {
    auto packet = new Packet("udpNm", makeShared<BytesChunk>(std::vector<uint8_t>{kind, 42}));
    socket.sendTo(packet, peer, par("port"));
    emit(registerSignal("udpSent"), long(kind));
}
void UdpNmDemo::request() {
    Enter_Method("request");
    if (!client || active) throw cRuntimeError("UDP request while busy");
    active = true; requestedAt = simTime(); emit(registerSignal("udpState"), 1L);
    transmit(1); transmit(2);
    scheduleAfter(par("cycleTime"), cycle); scheduleAfter(par("holdTime"), release);
}
void UdpNmDemo::handleMessageWhenUp(cMessage *msg) {
    if (msg == cycle) { if (active) { transmit(1); scheduleAfter(par("cycleTime"), cycle); } }
    else if (msg == release || msg == timeout) { stop(); emit(registerSignal("udpState"), 0L); }
    else socket.processMessage(msg);
}
void UdpNmDemo::socketDataArrived(UdpSocket *, Packet *packet) {
    auto data = packet->peekDataAsBytes()->getBytes();
    if (data.size() == 2 && data[1] == 42) {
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
