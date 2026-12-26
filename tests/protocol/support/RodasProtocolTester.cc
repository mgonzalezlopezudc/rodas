// SPDX-License-Identifier: LGPL-3.0-or-later
#include "ProtocolTester.h"

namespace inet::protocoltest {

class RodasProtocolTester : public ProtocolTester
{
  protected:
    using ProtocolTester::finish;
    using ProtocolTester::receiveSignal;

    void finish() override
    {
        // INET 4.8 checks only ordered steps at finish. An open meanwhile
        // window still needs its minimum count and the full exclusion period.
        if (matchingMode && !decided && guardsOutstanding()) {
            finishing = true;
            decide(false, "simulation ended before all meanwhile windows closed");
        }
        // INET also accepts trailing optional steps at shutdown. Only untimed
        // watches may use shutdown as their deadline, even behind another watch.
        if (matchingMode && !decided) {
            for (size_t i = currentStep; i < program->steps.size(); ++i) {
                const auto& step = program->steps[i];
                if (step.type == StepType::Intercept)
                    continue;
                if (step.type != StepType::Never && step.type != StepType::AtMostOnce && step.type != StepType::Count)
                    break;
                if (step.pattern.fltHasWithin && step.pattern.fltWithin > SIMTIME_ZERO) {
                    finishing = true;
                    decide(false, "simulation ended before ordered step " + std::to_string(i) + " completed its window");
                    break;
                }
            }
        }
        ProtocolTester::finish();
    }

    void receiveSignal(cComponent *source, simsignal_t id, cObject *object, cObject *details) override
    {
        // INET 4.8 subscribes to additional signal names as scalar state.
        // Some carry packets instead, e.g. linFrameReceived and camGenerated.
        if (signalKinds.count(id) || !stateSignalNames.count(id)) {
            ProtocolTester::receiveSignal(source, id, object, details);
            return;
        }
        if (auto packet = dynamic_cast<const Packet *>(object)) {
            auto event = normalize(source, EventKind::Other, packet);
            event.signalName = cComponent::getSignalName(id);
            numObserved++;
            if (logEvents)
                logEvent(event);
            if (matchingMode && !decided)
                processMatch(event);
        }
    }
};

Define_Module(RodasProtocolTester);

} // namespace inet::protocoltest
