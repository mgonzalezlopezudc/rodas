// SPDX-License-Identifier: LGPL-3.0-or-later
#include "rodas/applications/automotive/management/CanNmDemo.h"
#include "inet/common/packet/Packet.h"
#include "inet/common/packet/chunk/BytesChunk.h"
#include "rodas/linklayer/can/common/CanTag_m.h"
#include "rodas/linklayer/can/mac/CanMac.h"

namespace inet { namespace can {
Define_Module(CanNmDemo);
simsignal_t CanNmDemo::stateSignal = registerSignal("nmState");
simsignal_t CanNmDemo::wakeIndicationSignal = registerSignal("nmWakeIndication");
simsignal_t CanNmDemo::unlockDelaySignal = registerSignal("unlockDelay");
simsignal_t CanNmDemo::serviceCommandSignal = registerSignal("serviceCommand");
simsignal_t CanNmDemo::serviceRejectedSignal = registerSignal("serviceRejected");
simsignal_t CanNmDemo::serviceConfirmationSignal = registerSignal("serviceConfirmation");

CanNmDemo::~CanNmDemo()
{
    cancelAndDelete(repeatRequest); cancelAndDelete(coordinatorSet); cancelAndDelete(coordinatorClear);
    cancelAndDelete(requestEvent); cancelAndDelete(releaseEvent);
    cancelAndDelete(repeatEvent); cancelAndDelete(secondRequestEvent); cancelAndDelete(serviceEvent); cancelAndDelete(cycleEvent);
    cancelAndDelete(timeoutEvent); cancelAndDelete(sleepEvent); cancelAndDelete(txTimeoutEvent);
    if (trackConfirmation) { unsubscribe(packetSentSignal, this); getParentModule()->unsubscribe(registerSignal("canTransmissionConfirmed"), this); }
}
void CanNmDemo::initialize(int stage)
{
    CanApp::initialize(stage);
    if (stage == INITSTAGE_LOCAL) {
        nm.configure(*this);
        trackConfirmation = par("trackTxConfirmation");
        if (trackConfirmation) {
            if (!nm.enabled() || simtime_t(par("txConfirmationTimeout")) <= SIMTIME_ZERO)
                throw cRuntimeError("Confirmation tracking requires the NM profile and a positive timeout");
            txTimeoutEvent = new cMessage("nmTxTimeout");
            subscribe(packetSentSignal, this);
            getParentModule()->subscribe(registerSignal("canTransmissionConfirmed"), this);
        }
        repeatRequest = new cMessage("repeatRequest");
        coordinatorSet = new cMessage("coordinatorSet"); coordinatorClear = new cMessage("coordinatorClear");
        if (!nm.enabled() && (par("coordinatorSetAt").doubleValue() >= 0 || par("coordinatorClearAt").doubleValue() >= 0))
            throw cRuntimeError("Coordinator signaling requires the NM profile");
        repeatTime = par("repeatTime"); cycleTime = par("cycleTime");
        timeoutTime = par("nmTimeout"); waitTime = par("waitSleepTime");
        nmBase = par("nmBase").intValue();
        role = par("serviceRole").stdstringValue();
        startupPolicy = par("startupPolicy").stdstringValue();
        if (repeatTime <= SIMTIME_ZERO || cycleTime <= SIMTIME_ZERO || timeoutTime <= SIMTIME_ZERO || waitTime <= SIMTIME_ZERO || nmBase > 0x7f0 || canId < nmBase || canId > nmBase + 15 || frameFormat != CAN_CBFF || useIsoTp || !receiveEnabled || sendCount != 0 || (role != "none" && role != "body" && role != "lock") || par("serviceDelay").doubleValue() < 0)
            throw cRuntimeError("Invalid CanNmDemo timing, identifier or CanApp configuration");
        if (role == "body" && startupPolicy != "immediate") {
            auto peer = par("servicePeerNmId").intValue();
            if (peer < nmBase || peer > nmBase + 15 || peer == canId)
                throw cRuntimeError("The service peer must have a distinct network management identifier");
        }
        requestEvent = new cMessage("request"); releaseEvent = new cMessage("release");
        repeatEvent = new cMessage("repeatEnd"); secondRequestEvent = new cMessage("secondRequest"); serviceEvent = new cMessage("doorCommand"); cycleEvent = new cMessage("nmCycle");
        timeoutEvent = new cMessage("nmTimeout"); sleepEvent = new cMessage("waitSleep");
    }
}
void CanNmDemo::handleStartOperation(LifecycleOperation *operation)
{
    CanApp::handleStartOperation(operation);
    emit(stateSignal, static_cast<long>(state));
    if (par("alwaysActive").boolValue()) {
        requested = true;
        changeState(NORMAL);
        refreshTimeout();
        scheduleAt(simTime(), cycleEvent);
    }
    simtime_t setAt = par("coordinatorSetAt"), clearAt = par("coordinatorClearAt");
    if (setAt >= simTime()) scheduleAt(setAt, coordinatorSet);
    if (clearAt >= simTime()) scheduleAt(clearAt, coordinatorClear);
    simtime_t repeatAt = par("repeatRequestAt");
    if (repeatAt >= simTime()) scheduleAt(repeatAt, repeatRequest);
    simtime_t requestAt = par("requestAt");
    simtime_t releaseAt = par("releaseAt");
    if (requestAt >= simTime()) scheduleAt(requestAt, requestEvent);
    if (releaseAt >= simTime()) scheduleAt(releaseAt, releaseEvent);
    simtime_t second = par("secondRequestAt");
    if (second >= simTime()) scheduleAt(second, secondRequestEvent);
}
void CanNmDemo::cancelEvents()
{
    awaitingConfirmation = pendingService = peerReady = false;
    pendingNmFrames.clear();
    if (txTimeoutEvent) cancelEvent(txTimeoutEvent);
    cancelEvent(repeatRequest); cancelEvent(coordinatorSet); cancelEvent(coordinatorClear);
    coordinatorIndicated = false; nm.coordinatorReady = false;
    cancelEvent(requestEvent); cancelEvent(releaseEvent); cancelEvent(repeatEvent);
    cancelEvent(cycleEvent); cancelEvent(timeoutEvent); cancelEvent(sleepEvent); cancelEvent(secondRequestEvent); cancelEvent(serviceEvent);
}
void CanNmDemo::handleStopOperation(LifecycleOperation *operation)
{
    cancelEvents(); CanApp::handleStopOperation(operation);
}
void CanNmDemo::handleCrashOperation(LifecycleOperation *operation)
{
    cancelEvents(); CanApp::handleCrashOperation(operation);
}
void CanNmDemo::changeState(State next)
{
    if (*par("managedController").stringValue()) {
        auto controller = check_and_cast<CanMac *>(getModuleByPath(par("managedController")));
        if (next == BUS_SLEEP)
            controller->requestSleep();
        else if (state == BUS_SLEEP)
            controller->requestWake();
    }
    if (next != REPEAT)
        nm.repeatRequest = false;
    if (next == PREPARE_SLEEP || next == BUS_SLEEP)
        nm.activeWakeup = false;
    state = next;
    if (next == PREPARE_SLEEP || next == BUS_SLEEP) coordinatorIndicated = false;
    emit(stateSignal, static_cast<long>(state));
    EV_INFO << "NM state " << static_cast<int>(state) << endl;
}
void CanNmDemo::scheduleTxTimeout()
{
    cancelEvent(txTimeoutEvent);
    if (!pendingNmFrames.empty()) {
        simtime_t earliest = pendingNmFrames.begin()->second;
        for (const auto& entry : pendingNmFrames) earliest = std::min(earliest, entry.second);
        scheduleAt(earliest, txTimeoutEvent);
    }
}
void CanNmDemo::receiveSignal(cComponent *, simsignal_t signal, cObject *object, cObject *)
{
    if (sendingNm && signal == packetSentSignal) {
        auto packet = check_and_cast<Packet *>(object);
        pendingNmFrames[packet->getTreeId()] = simTime() + simtime_t(par("txConfirmationTimeout"));
        scheduleTxTimeout();
    }
}
void CanNmDemo::receiveSignal(cComponent *, simsignal_t signal, intval_t tree, cObject *)
{
    if (signal == registerSignal("canTransmissionConfirmed") && pendingNmFrames.erase(tree)) {
        Enter_Method_Silent();
        emit(registerSignal("nmTxConfirmed"), tree);
        scheduleTxTimeout();
        if (state == REPEAT || state == NORMAL) refreshTimeout();
    }
}
void CanNmDemo::refreshTimeout()
{
    cancelEvent(timeoutEvent); scheduleAt(simTime() + timeoutTime, timeoutEvent);
}
void CanNmDemo::enterRepeat()
{
    cancelEvent(sleepEvent); cancelEvent(repeatEvent); cancelEvent(cycleEvent);
    if (state == BUS_SLEEP || state == PREPARE_SLEEP)
        nm.activeWakeup = requested;
    changeState(REPEAT);
    refreshTimeout();
    scheduleAt(simTime() + repeatTime, repeatEvent);
    scheduleAt(simTime(), cycleEvent);
}
std::vector<uint8_t> CanNmDemo::buildPayloadBytes(uint16_t len, CanFrameFormat fmt, uint16_t dlc)
{
    if (canId == 0x500 || canId == 0x501) {
        std::vector<uint8_t> bytes(len, 0);
        if (!bytes.empty()) bytes[0] = requestNumber; // request number for this single-request experiment
        return bytes;
    }
    if (nm.enabled()) {
        if (len != 8)
            throw cRuntimeError("The fixed CanNm profile requires eight bytes");
        return nm.encode();
    }
    return CanApp::buildPayloadBytes(len, fmt, dlc);
}
void CanNmDemo::sendService(uint32_t identifier)
{
    if (identifier == 0x500) emit(serviceCommandSignal, long(requestNumber));
    auto oldId = canId;
    canId = identifier;
    sendCanFrame(false, false);
    canId = oldId;
}
void CanNmDemo::requestFromDoor(uint8_t number)
{
    Enter_Method("requestFromDoor");
    if (role != "body" || !number || awaitingConfirmation || pendingService || serviceEvent->isScheduled())
        throw cRuntimeError("Invalid or overlapping door request");
    requestNumber = number;
    requestTime = simTime();
    awaitingConfirmation = true;
    peerReady = false;
    requested = true;
    if (state == BUS_SLEEP || state == PREPARE_SLEEP) enterRepeat();
    else if (state == READY_SLEEP) { changeState(NORMAL); scheduleAt(simTime(), cycleEvent); }
    scheduleAt(simTime() + simtime_t(par("serviceDelay")), serviceEvent);
}
void CanNmDemo::sendNm()
{
    sendingNm = trackConfirmation;
    sendCanFrame(false, false);
    sendingNm = false;
    if (!trackConfirmation) refreshTimeout();
}
void CanNmDemo::handleMessageWhenUp(cMessage *msg)
{
    if (msg == requestEvent || msg == secondRequestEvent) {
        requested = true;
        if (msg == requestEvent && role == "body") {
            requestTime = simTime();
            peerReady = false;
            awaitingConfirmation = true;
            scheduleAt(simTime() + simtime_t(par("serviceDelay")), serviceEvent);
        }
        if (state == BUS_SLEEP || state == PREPARE_SLEEP) enterRepeat();
        else if (state == READY_SLEEP) { changeState(NORMAL); scheduleAt(simTime(), cycleEvent); }
    }
    else if (msg == coordinatorSet || msg == coordinatorClear) {
        nm.coordinatorReady = msg == coordinatorSet;
        if (state == REPEAT || state == NORMAL || state == READY_SLEEP) sendNm();
    }
    else if (msg == repeatRequest) {
        if (state == NORMAL || state == READY_SLEEP) {
            nm.repeatRequest = true;
            enterRepeat();
        }
    }
    else if (msg == serviceEvent) {
        if (startupPolicy == "immediate" || peerReady)
            sendService(0x500);
        else if (startupPolicy == "queue")
            pendingService = true;
        else {
            awaitingConfirmation = false;
            emit(serviceRejectedSignal, long(requestNumber));
        }
    }
    else if (msg == releaseEvent) {
        if (par("alwaysActive").boolValue()) return;
        requested = false;
        if (state == NORMAL) { cancelEvent(cycleEvent); changeState(READY_SLEEP); }
    }
    else if (msg == repeatEvent) {
        if (requested) changeState(NORMAL);
        else { cancelEvent(cycleEvent); changeState(READY_SLEEP); }
    }
    else if (msg == cycleEvent) {
        sendNm();
        scheduleAt(simTime() + cycleTime, cycleEvent);
    }
    else if (msg == txTimeoutEvent) {
        for (auto it = pendingNmFrames.begin(); it != pendingNmFrames.end();) {
            if (it->second <= simTime()) {
                emit(registerSignal("nmTxTimeout"), it->first);
                it = pendingNmFrames.erase(it);
            }
            else ++it;
        }
        scheduleTxTimeout();
    }
    else if (msg == timeoutEvent) {
        if (state == READY_SLEEP) { changeState(PREPARE_SLEEP); scheduleAt(simTime() + waitTime, sleepEvent); }
        else if (state == REPEAT || state == NORMAL) refreshTimeout();
    }
    else if (msg == sleepEvent) { lastExecuted = 0; changeState(BUS_SLEEP); }
    else {
        auto packet = check_and_cast<Packet *>(msg);
        auto ind = packet->findTag<CanInd>();
        if (ind && ind->getFrameFormat() == CAN_CBFF && packet->getDataLength() == B(8) &&
            packet->peekDataAsBytes()->getBytes()[0] != 0) {
            auto number = packet->peekDataAsBytes()->getBytes()[0];
            if (ind->getCanId() == 0x500 && role == "lock" && state != BUS_SLEEP && state != PREPARE_SLEEP && number != lastExecuted) {
                lastExecuted = number; requestNumber = number; sendService(0x501);
            }
            else if (ind->getCanId() == 0x501 && role == "body" && awaitingConfirmation && number == requestNumber) {
                awaitingConfirmation = false;
                emit(serviceConfirmationSignal, long(number));
                emit(unlockDelaySignal, simTime() - requestTime);
            }
        }
        const bool management = ind && ind->getFrameFormat() == CAN_CBFF &&
                ind->getCanId() >= nmBase && ind->getCanId() <= nmBase + 15;
        if (management && nm.enabled() && !nm.relevant(packet->peekDataAsBytes()->getBytes())) {
            delete packet;
            return;
        }
        if (ind && role == "body" && awaitingConfirmation && ind->getFrameFormat() == CAN_CBFF &&
                ind->getCanId() == static_cast<uint32_t>(par("servicePeerNmId").intValue()) && packet->getDataLength() == B(8)) {
            peerReady = true;
            if (pendingService) { pendingService = false; sendService(0x500); }
        }
        if (management) {
            if (nm.enabled() && (state == REPEAT || state == NORMAL || state == READY_SLEEP)) {
                bool ready = packet->peekDataAsBytes()->getBytes()[1] & 0x08;
                if (ready != coordinatorIndicated) {
                    coordinatorIndicated = ready;
                    emit(registerSignal("nmCoordinatorReady"), long(ready));
                }
            }
            if (state == BUS_SLEEP) {
                // The upper layer is notified; passive startup is a separate choice.
                emit(wakeIndicationSignal, 1L);
                if (par("passiveStartup").boolValue()) enterRepeat();
            }
            else if (state == PREPARE_SLEEP) enterRepeat();
            else if (nm.detectNodes && (state == NORMAL || state == READY_SLEEP) &&
                     (packet->peekDataAsBytes()->getBytes()[1] & 1))
                enterRepeat();
            else refreshTimeout();
        }
        CanApp::handleMessageWhenUp(packet);
    }
}
}}
