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
