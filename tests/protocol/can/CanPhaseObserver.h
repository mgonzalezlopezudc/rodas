// SPDX-License-Identifier: LGPL-3.0-or-later
#ifndef __RODAS_CAN_PHASE_OBSERVER_H
#define __RODAS_CAN_PHASE_OBSERVER_H

#include "rodas/physicallayer/wired/can/CanBus.h"

// The medium resolves bids and schedules flags centrally. Observe that
// state separately from the notifications it sends to individual PHYs.
class CanPhaseObserver : public inet::physicallayer::CanBus
{
  protected:
    void handleMessage(omnetpp::cMessage *msg) override
    {
        using namespace inet::physicallayer;
        auto *signal = dynamic_cast<CanSignal *>(msg);
        if (signal && (signal->getSignalType() == CAN_SIG_ARB_BID || signal->getSignalType() == CAN_SIG_ERROR_FRAME ||
                       signal->getSignalType() == CAN_SIG_OVERLOAD_FRAME))
            emit(registerSignal("driveRequest"), long(msg->getArrivalGate()->getIndex()));
        if (msg == arbTimer && pendingBids.size() == 2) {
            const auto *a = pendingBids.begin()->second;
            const auto *b = pendingBids.rbegin()->second;
            for (size_t i = 0; i < std::min(a->getWireBitsArraySize(), b->getWireBitsArraySize()); ++i)
                if (a->getWireBits(i) != b->getWireBits(i)) {
                    // Sign identifies the recessive bidder (+ for higher port).
                    emit(registerSignal("firstDifference"), b->getWireBits(i) ? long(i) : -long(i));
                    break;
                }
        }
        if (msg == errorAbortTimer)
            for (int port : pendingErrorDetectorPorts)
                emit(registerSignal("scheduledDetector"), long(port));
        const auto before = phase;
        const bool resolving = msg == arbTimer;
        const bool checkingDelay = msg == transmitterBitErrorTimer;
        CanBus::handleMessage(msg);
        if (resolving && phase == BusPhase::DATA)
            for (int port : activeWinnerPorts)
                emit(registerSignal("frameStarter"), long(port));
        if (checkingDelay && phase == BusPhase::DATA)
            for (int port : activeWinnerPorts)
                emit(registerSignal("continuingTransmitter"), long(port));
        if (before != BusPhase::ERROR_OVERLOAD && phase == BusPhase::ERROR_OVERLOAD && !currentErrorIsOverload)
            emit(registerSignal("dominantInterval"), (errorDominantEndTime - errorFlagStartTime).dbl());
    }
};
Define_Module(CanPhaseObserver);
#endif
