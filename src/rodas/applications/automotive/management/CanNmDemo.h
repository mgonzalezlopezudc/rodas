// SPDX-License-Identifier: LGPL-3.0-or-later
#ifndef __RODAS_CANNMDEMO_H
#define __RODAS_CANNMDEMO_H

#include "rodas/applications/canapp/CanApp.h"
#include <map>

#include "rodas/applications/automotive/management/NmPdu.h"
namespace inet { namespace can {

// A deliberately bounded network-management experiment; see the example README.
class INET_API CanNmDemo : public CanApp, public cListener
{
  protected:
    enum State { BUS_SLEEP, REPEAT, NORMAL, READY_SLEEP, PREPARE_SLEEP };
    State state = BUS_SLEEP;
    NmPdu nm;
    cMessage *repeatRequest = nullptr, *coordinatorSet = nullptr, *coordinatorClear = nullptr;
    opp_component_ptr<CanNmDemo> shutdownPartner;
    void tryPrepareSleep();
    void prepareSleep();
    bool coordinatorIndicated = false, waitingForCoordinator = false;
    uint16_t coordinatorPeers = 0, readyPeers = 0;
    cMessage *clusterExpiry = nullptr;
    simtime_t clusterDeadlines[8] = {};
    uint8_t activeClusters = 0;
    void updateClusterRequests(uint8_t mask);
    void scheduleClusterExpiry();
    void sendNm();
    bool requested = false;
    cMessage *requestEvent = nullptr, *releaseEvent = nullptr, *repeatEvent = nullptr, *secondRequestEvent = nullptr, *serviceEvent = nullptr;
    cMessage *cycleEvent = nullptr, *timeoutEvent = nullptr, *sleepEvent = nullptr, *txTimeoutEvent = nullptr;
    std::map<long, simtime_t> pendingNmFrames;
    bool trackConfirmation = false, sendingNm = false;
    void scheduleTxTimeout();
    void receiveSignal(cComponent *, simsignal_t, cObject *, cObject *) override;
    void receiveSignal(cComponent *, simsignal_t, intval_t, cObject *) override;
    simtime_t repeatTime, cycleTime, timeoutTime, waitTime;
    uint32_t nmBase = 0;
    std::string role;
    simtime_t requestTime;
    uint8_t requestNumber = 1;
    uint8_t lastExecuted = 0;
    bool awaitingConfirmation = false, pendingService = false, peerReady = false;
    std::string startupPolicy;
    static simsignal_t stateSignal, wakeIndicationSignal, unlockDelaySignal, serviceCommandSignal, serviceRejectedSignal, serviceConfirmationSignal;
    void initialize(int stage) override;
    void handleStartOperation(LifecycleOperation *operation) override;
    void handleStopOperation(LifecycleOperation *operation) override;
    void handleCrashOperation(LifecycleOperation *operation) override;
    void handleMessageWhenUp(cMessage *msg) override;
    void changeState(State next);
    void enterRepeat();
    void refreshTimeout();
    void cancelEvents();
    void sendService(uint32_t identifier);
    std::vector<uint8_t> buildPayloadBytes(uint16_t len, CanFrameFormat fmt, uint16_t dlc) override;
  public:
    ~CanNmDemo() override;
    void requestFromDoor(uint8_t number);
};
}}
#endif
