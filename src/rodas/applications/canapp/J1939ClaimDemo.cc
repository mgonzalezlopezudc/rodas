// SPDX-License-Identifier: LGPL-3.0-or-later
#include "rodas/applications/canapp/J1939ClaimDemo.h"
#include "inet/common/packet/Packet.h"
#include "inet/common/packet/chunk/BytesChunk.h"
#include "rodas/linklayer/can/common/CanTag_m.h"
namespace inet { namespace can {
Define_Module(J1939ClaimDemo);
simsignal_t J1939ClaimDemo::addressSignal = registerSignal("claimedAddress");
simsignal_t J1939ClaimDemo::deliverySignal = registerSignal("directedDelivery");
J1939ClaimDemo::~J1939ClaimDemo()
{
    cancelAndDelete(connectEvent); cancelAndDelete(disconnectEvent); cancelAndDelete(reconnectEvent);
    cancelAndDelete(settleEvent); cancelAndDelete(directEvent);
}
void J1939ClaimDemo::initialize(int stage)
{
    CanApp::initialize(stage);
    if (stage == INITSTAGE_LOCAL) {
        name = std::stoull(par("controllerName").stdstringValue(), nullptr, 0);
        peer = std::stoull(par("peerName").stdstringValue(), nullptr, 0);
        address = par("preferredAddress"); alternative = par("alternativeAddress");
        if (address < 0 || address >= 254 || alternative < 0 || alternative >= 254 ||
            address == alternative || frameFormat != CAN_CEFF || !receiveEnabled || useIsoTp ||
            payloadLength != 8 || sendCount != 0 || simtime_t(par("claimWait")) <= SIMTIME_ZERO)
            throw cRuntimeError("Invalid address-claim experiment parameters");
        connectEvent = new cMessage("connect"); disconnectEvent = new cMessage("disconnect");
        reconnectEvent = new cMessage("reconnect"); settleEvent = new cMessage("claimSettle");
        directEvent = new cMessage("directedSend");
    }
}
void J1939ClaimDemo::handleStartOperation(LifecycleOperation *op)
{
    CanApp::handleStartOperation(op);
    auto scheduleOptional = [this](const char *parameter, cMessage *event) {
        simtime_t at = par(parameter);
        if (at >= simTime()) scheduleAt(at, event);
    };
    scheduleOptional("connectAt", connectEvent); scheduleOptional("disconnectAt", disconnectEvent);
    scheduleOptional("reconnectAt", reconnectEvent); scheduleOptional("directAt", directEvent);
}
void J1939ClaimDemo::stopEvents()
{
    cancelEvent(connectEvent); cancelEvent(disconnectEvent); cancelEvent(reconnectEvent);
    cancelEvent(settleEvent); cancelEvent(directEvent); online = usable = false; peers.clear();
}
void J1939ClaimDemo::handleStopOperation(LifecycleOperation *op) { stopEvents(); CanApp::handleStopOperation(op); }
void J1939ClaimDemo::handleCrashOperation(LifecycleOperation *op) { stopEvents(); CanApp::handleCrashOperation(op); }
std::vector<uint8_t> J1939ClaimDemo::buildPayloadBytes(uint16_t len, CanFrameFormat fmt, uint16_t dlc)
{
    if ((canId & 0x03ffff00) == 0x00eeff00) {
        std::vector<uint8_t> result(8);
        for (int i = 0; i < 8; ++i) result[i] = (name >> (8 * i)) & 0xff;
        return result;
    }
    return CanApp::buildPayloadBytes(len, fmt, dlc);
}
void J1939ClaimDemo::sendClaim()
{
    canId = 0x18eeff00 | address;
    sendCanFrame(false, false);
}
void J1939ClaimDemo::scheduleClaim()
{
    usable = false;
    cancelEvent(settleEvent);
    sendClaim();
    scheduleAt(simTime() + simtime_t(par("claimWait")), settleEvent);
}
void J1939ClaimDemo::handleMessageWhenUp(cMessage *msg)
{
    if (msg == connectEvent || msg == reconnectEvent) { online = true; peers.clear(); scheduleClaim(); }
    else if (msg == disconnectEvent) { online = usable = false; cancelEvent(settleEvent); peers.clear(); }
    else if (msg == settleEvent) { usable = true; emit(addressSignal, long(address)); }
    else if (msg == directEvent) {
        auto it = peers.find(peer);
        if (online && usable && it != peers.end()) {
            canId = 0x18ef0000 | (it->second << 8) | address;
            sendCanFrame(false, false);
        }
    }
    else {
        auto packet = check_and_cast<Packet *>(msg);
        auto ind = packet->findTag<CanInd>();
        if (online && ind && ind->getFrameFormat() == CAN_CEFF && packet->getDataLength() == B(8)) {
            uint32_t id = ind->getCanId();
            if ((id & 0x03ffff00) == 0x00eeff00) {
                auto bytes = packet->peekDataAsBytes()->getBytes();
                uint64_t other = 0;
                for (int i = 0; i < 8; ++i) other |= uint64_t(bytes[i]) << (8 * i);
                int claimed = id & 0xff;
                peers[other] = claimed;
                if (other != name && claimed == address) {
                    if (other < name) {
                        if (address == alternative) { usable = false; cancelEvent(settleEvent); }
                        else { address = alternative; scheduleClaim(); }
                    }
                    else sendClaim();
                }
            }
            else if ((id & 0x03ff0000) == 0x00ef0000 && ((id >> 8) & 0xff) == address && usable)
                emit(deliverySignal, long(id & 0xff));
        }
        CanApp::handleMessageWhenUp(packet);
    }
}
}}
