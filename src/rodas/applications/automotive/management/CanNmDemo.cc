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
    cancelAndDelete(clusterExpiry);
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
        simtime_t clusterTimeout = par("pnClusterTimeout");
        if (clusterTimeout < SIMTIME_ZERO || (clusterTimeout > SIMTIME_ZERO && (!nm.enabled() || !nm.clusters)))
            throw cRuntimeError("PN expiry requires an NM profile, cluster mask and positive timeout");
        if (clusterTimeout > SIMTIME_ZERO)
            clusterExpiry = new cMessage("pnClusterExpiry");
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
        auto peerMask = par("coordinatorPeerMask").intValue();
        auto peerId = par("coordinatorPeerNmId").intValue();
        if (peerMask < 0 || peerMask > 0xffff || (peerMask && peerId != -1))
            throw cRuntimeError("Invalid coordinator peer selection");
        if (par("waitForCoordinatorReady").boolValue()) {
            if (!nm.enabled() || canId < nmBase || canId > nmBase + 15 ||
                (!peerMask && (peerId < nmBase || peerId > nmBase + 15)))
                throw cRuntimeError("Coordinator gating requires peer NM identifiers");
            coordinatorPeers = peerMask ? peerMask : (1u << (peerId - nmBase));
            if (coordinatorPeers & (1u << (canId - nmBase)))
                throw cRuntimeError("Coordinator peers cannot include the local NM identifier");
        }
        else if (peerMask)
            throw cRuntimeError("Coordinator peer mask requires sleep gating");
        if (par("distributedReady").boolValue() && (!coordinatorPeers || *par("shutdownPartner").stringValue()))
            throw cRuntimeError("Distributed readiness requires peer gating and no local partner");
        if (*par("shutdownPartner").stringValue()) {
            shutdownPartner = getModuleFromPar<CanNmDemo>(par("shutdownPartner"), this);
            if (!coordinatorPeers || shutdownPartner == this ||
                !*shutdownPartner->par("shutdownPartner").stringValue() ||
                shutdownPartner->getModuleByPath(shutdownPartner->par("shutdownPartner").stringValue()) != this)
                throw cRuntimeError("Coordinated sleep requires reciprocal partners with peer readiness gating");
        }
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
    coordinatorIndicated = waitingForCoordinator = false; readyPeers = 0; nm.coordinatorReady = false;
    if (clusterExpiry) cancelEvent(clusterExpiry);
    activeClusters = 0;
    for (auto& deadline : clusterDeadlines) deadline = SIMTIME_ZERO;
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
    if (par("distributedReady").boolValue()) {
        if (next == READY_SLEEP) {
            // Advertise readiness until the local timeout and every peer's bit agree.
            nm.coordinatorReady = true;
            cancelEvent(cycleEvent);
            scheduleAt(simTime(), cycleEvent);
            refreshTimeout();
        }
        else {
            nm.coordinatorReady = false;
            if (next == PREPARE_SLEEP || next == BUS_SLEEP) cancelEvent(cycleEvent);
        }
    }
    if (next != READY_SLEEP) waitingForCoordinator = false;
    if (next == PREPARE_SLEEP || next == BUS_SLEEP) { coordinatorIndicated = false; readyPeers = 0; }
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
void CanNmDemo::scheduleClusterExpiry()
{
    cancelEvent(clusterExpiry);
    simtime_t earliest;
    bool found = false;
    for (int bit = 0; bit < 8; ++bit) {
        if ((activeClusters & (1 << bit)) && (!found || clusterDeadlines[bit] < earliest)) {
            earliest = clusterDeadlines[bit];
            found = true;
        }
    }
    if (found) scheduleAt(earliest, clusterExpiry);
}
void CanNmDemo::updateClusterRequests(uint8_t mask)
{
    uint8_t before = activeClusters;
    for (int bit = 0; bit < 8; ++bit) {
        if (mask & (1 << bit)) {
            activeClusters |= 1 << bit;
            clusterDeadlines[bit] = simTime() + simtime_t(par("pnClusterTimeout"));
        }
    }
    if (before != activeClusters) emit(registerSignal("nmActiveClusters"), long(activeClusters));
    scheduleClusterExpiry();
}
void CanNmDemo::refreshTimeout()
{
    waitingForCoordinator = false;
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
    if (par("waitForCoordinatorReady").boolValue()) { coordinatorIndicated = false; readyPeers = 0; }
    if (state == BUS_SLEEP || state == PREPARE_SLEEP) enterRepeat();
    else if (state == READY_SLEEP) { cancelEvent(cycleEvent); changeState(NORMAL); scheduleAt(simTime(), cycleEvent); }
    scheduleAt(simTime() + simtime_t(par("serviceDelay")), serviceEvent);
}
void CanNmDemo::sendNm()
{
    sendingNm = trackConfirmation;
    sendCanFrame(false, false);
    sendingNm = false;
    if (!trackConfirmation && !(par("distributedReady").boolValue() && state == READY_SLEEP)) refreshTimeout();
}
void CanNmDemo::prepareSleep()
{
    Enter_Method_Silent();
    cancelEvent(timeoutEvent);
    changeState(PREPARE_SLEEP);
    scheduleAfter(waitTime, sleepEvent);
}

void CanNmDemo::tryPrepareSleep()
{
    if (state != READY_SLEEP || !waitingForCoordinator ||
        (par("waitForCoordinatorReady").boolValue() && !coordinatorIndicated))
        return;
    // Two co-located channel controllers share a barrier. Each obtains its own
    // remote readiness bits over CAN and must finish its own inactivity timer.
    if (shutdownPartner) {
        if (shutdownPartner->state != READY_SLEEP || !shutdownPartner->waitingForCoordinator ||
            !shutdownPartner->coordinatorIndicated)
            return;
        shutdownPartner->prepareSleep();
    }
    prepareSleep();
}

void CanNmDemo::handleMessageWhenUp(cMessage *msg)
{
    if (msg == requestEvent || msg == secondRequestEvent) {
        requested = true;
        if (par("waitForCoordinatorReady").boolValue()) { coordinatorIndicated = false; readyPeers = 0; }
        if (msg == requestEvent && role == "body") {
            requestTime = simTime();
            peerReady = false;
            awaitingConfirmation = true;
            scheduleAt(simTime() + simtime_t(par("serviceDelay")), serviceEvent);
        }
        if (state == BUS_SLEEP || state == PREPARE_SLEEP) enterRepeat();
        else if (state == READY_SLEEP) { cancelEvent(cycleEvent); changeState(NORMAL); scheduleAt(simTime(), cycleEvent); }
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
    else if (msg == clusterExpiry) {
        for (int bit = 0; bit < 8; ++bit)
            if ((activeClusters & (1 << bit)) && clusterDeadlines[bit] <= simTime())
                activeClusters &= ~(1 << bit);
        emit(registerSignal("nmActiveClusters"), long(activeClusters));
        scheduleClusterExpiry();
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
        if (state == READY_SLEEP) {
            waitingForCoordinator = true;
            tryPrepareSleep();
        }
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
            if (clusterExpiry && packet->getDataLength() == B(8)) {
                auto bytes = packet->peekDataAsBytes()->getBytes();
                if (bytes[1] & 0x40) updateClusterRequests(bytes[2] & nm.clusters);
            }
            uint16_t peerBit = 1u << (ind->getCanId() - nmBase);
            if (nm.enabled() && (state == REPEAT || state == NORMAL || state == READY_SLEEP) &&
                (!par("waitForCoordinatorReady").boolValue() || (coordinatorPeers & peerBit))) {
                const auto control = packet->peekDataAsBytes()->getBytes()[1];
                bool ready = control & 0x08;
                if (par("waitForCoordinatorReady").boolValue()) {
                    if (ready) readyPeers |= peerBit;
                    else readyPeers &= ~peerBit;
                    ready = (readyPeers & coordinatorPeers) == coordinatorPeers;
                }
                if (ready != coordinatorIndicated) {
                    coordinatorIndicated = ready;
                    emit(registerSignal("nmCoordinatorReady"), long(ready));
                }
                // A simultaneous repeat request takes priority over coordinated sleep.
                if (ready && waitingForCoordinator && state == READY_SLEEP && !(nm.detectNodes && (control & 1))) {
                    tryPrepareSleep();
                    if (state == PREPARE_SLEEP) {
                        CanApp::handleMessageWhenUp(packet);
                        return;
                    }
                }
            }
            // A ready announcement is not a wake request. Continue listening for
            // revocation while peers finish their independent timeout.
            bool readyAnnouncement = par("distributedReady").boolValue() && nm.enabled() &&
                    (coordinatorPeers & peerBit) && (packet->peekDataAsBytes()->getBytes()[1] & 0x08) &&
                    !(packet->peekDataAsBytes()->getBytes()[1] & 1);
            if (readyAnnouncement && (state == PREPARE_SLEEP || state == BUS_SLEEP)) {
                CanApp::handleMessageWhenUp(packet);
                return;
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
            else if (!(par("distributedReady").boolValue() && state == READY_SLEEP && readyAnnouncement)) refreshTimeout();
        }
        CanApp::handleMessageWhenUp(packet);
    }
}
}}
