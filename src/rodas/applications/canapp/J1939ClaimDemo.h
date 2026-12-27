// SPDX-License-Identifier: LGPL-3.0-or-later
#ifndef __RODAS_J1939CLAIMDEMO_H
#define __RODAS_J1939CLAIMDEMO_H
#include <map>
#include "rodas/applications/canapp/CanApp.h"
namespace inet { namespace can {
// Small, explicitly non-conformance address-claim and directed delivery experiment.
class INET_API J1939ClaimDemo : public CanApp
{
    uint64_t name = 0, peer = 0;
    int address = 0, alternative = 0;
    bool online = false, usable = false;
    std::map<uint64_t, int> peers;
    cMessage *connectEvent = nullptr, *disconnectEvent = nullptr, *reconnectEvent = nullptr;
    cMessage *settleEvent = nullptr, *directEvent = nullptr;
    static simsignal_t addressSignal, deliverySignal;
    void initialize(int stage) override;
    void handleStartOperation(LifecycleOperation *) override;
    void handleStopOperation(LifecycleOperation *) override;
    void handleCrashOperation(LifecycleOperation *) override;
    void handleMessageWhenUp(cMessage *) override;
    std::vector<uint8_t> buildPayloadBytes(uint16_t, CanFrameFormat, uint16_t) override;
    void sendClaim();
    void scheduleClaim();
    void stopEvents();
  public:
    ~J1939ClaimDemo() override;
};
}}
#endif
