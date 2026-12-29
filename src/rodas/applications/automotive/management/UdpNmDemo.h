// SPDX-License-Identifier: LGPL-3.0-or-later
#ifndef __RODAS_UDPNMDEMO_H
#define __RODAS_UDPNMDEMO_H
#include "inet/applications/base/ApplicationBase.h"
#include "inet/transportlayer/contract/udp/UdpSocket.h"
#include "rodas/applications/automotive/management/NmPdu.h"
namespace inet::can {
class INET_API UdpNmDemo : public ApplicationBase, public UdpSocket::ICallback
{
    NmPdu nm;
    enum State { BUS_SLEEP, REPEAT, NORMAL, READY_SLEEP, PREPARE_SLEEP };
    State state = BUS_SLEEP;
    cMessage *repeatEnd = nullptr, *sleep = nullptr, *repeatRequest = nullptr;
    void changeState(State next);
    void enterRepeat();
    void handleNmTimer(cMessage *msg);
    UdpSocket socket;
    L3Address peer;
    cMessage *cycle = nullptr, *release = nullptr, *timeout = nullptr;
    bool active = false, client = false;
    simtime_t requestedAt;
    void initialize(int stage) override;
    void handleStartOperation(LifecycleOperation *) override;
    void handleStopOperation(LifecycleOperation *) override;
    void handleCrashOperation(LifecycleOperation *) override;
    void handleMessageWhenUp(cMessage *) override;
    void socketDataArrived(UdpSocket *, Packet *) override;
    void socketErrorArrived(UdpSocket *, Indication *ind) override { delete ind; }
    void socketClosed(UdpSocket *) override {}
    void transmit(uint8_t kind);
    void stop();
  public:
    ~UdpNmDemo() override;
    void request();
};
}
#endif
