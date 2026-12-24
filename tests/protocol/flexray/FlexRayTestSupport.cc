//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#include "FlexRayTestSupport.h"
#include "rodas/linklayer/flexray/FlexRayController.h"

namespace inet::flexray {

Define_Module(FlexRayTestHost);

protocoltest::Action FlexRayTestSupport::epoch(const char *controller, int cycle, simtime_t time, bool synchronize)
{
    return protocoltest::action().at(0).run<FlexRayController>(controller, [cycle, time, synchronize](FlexRayController& cc) {
        cc.startAtEpoch(cycle, cc.clock->computeClockTimeFromSimTime(time), synchronize);
    });
}

protocoltest::Action FlexRayTestSupport::epochAt(const char *controller, simtime_t invokeTime, int cycle, simtime_t time, bool synchronize)
{
    return protocoltest::action().at(invokeTime.dbl()).run<FlexRayController>(controller, [cycle, time, synchronize](FlexRayController& cc) {
        cc.startAtEpoch(cycle, cc.clock->computeClockTimeFromSimTime(time), synchronize);
    });
}

int FlexRayTestSupport::macrotick(const FlexRayController& controller)
{
    return controller.getMacrotick();
}

int FlexRayTestSupport::state(const FlexRayController& controller)
{
    return controller.state;
}

int FlexRayTestSupport::passiveRecoveryPairs(const FlexRayController& controller)
{
    return controller.passiveRecoveryPairs;
}

int FlexRayTestSupport::missingDoubleCycles(const FlexRayController& controller)
{
    return controller.missingDoubleCycles;
}

void FlexRayTestSupport::markAssembledFrame(FlexRayController& controller, int channel)
{
    auto& frame = controller.slots.at(channel).outgoing;
    if (frame == nullptr || !inspectFrame(frame.get(), 2) ||
        controller.staticSlotStart != SimTime(45, SIMTIME_US))
        throw cRuntimeError("Expected slot 2 frame assembled at 45 us");
    frame->addTag<DispatchProtocolReq>()->setProtocol(&flexrayProtocol);
}

} // namespace inet::flexray
