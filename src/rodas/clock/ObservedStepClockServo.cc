// SPDX-License-Identifier: LGPL-3.0-or-later
#include "inet/clock/servo/StepClockServo.h"

namespace inet {

class ObservedStepClockServo : public StepClockServo
{
    cMessage *expiry = nullptr;
    simtime_t window;
    bool lost = false;

    void initialize(int stage) override
    {
        StepClockServo::initialize(stage);
        if (stage == INITSTAGE_LOCAL) {
            simtime_t interval = par("expectedInterval");
            int count = par("syncReceiptTimeout");
            if (interval <= SIMTIME_ZERO || count <= 0)
                throw cRuntimeError("Expected a positive Sync interval and timeout count");
            window = interval * count;
            expiry = new cMessage("syncReceiptTimeout");
            expiry->setSchedulingPriority(1); // Process a same-tick update before the timeout.
        }
    }

    void handleMessage(cMessage *msg) override
    {
        if (msg != expiry)
            throw cRuntimeError("Unexpected clock servo event");
        lost = true;
        emit(registerSignal("syncLost"), 1L);
    }

  public:
    ~ObservedStepClockServo() override { cancelAndDelete(expiry); }

    void adjustClockForDifference(clocktime_t difference, ppm rate) override
    {
        Enter_Method("adjustClockForDifference");
        emit(registerSignal("syncOffset"), difference.asSimTime());
        StepClockServo::adjustClockForDifference(difference, rate);
        // Start after the first complete update. The observer remains
        // independent of steps and drift of the clock under test.
        rescheduleAfter(window, expiry);
        if (lost) {
            lost = false;
            emit(registerSignal("syncRestored"), 1L);
        }
    }
};

Define_Module(ObservedStepClockServo);

} // namespace inet
