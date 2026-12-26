//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.physicallayer.wired.flexray;

import inet.common.SimpleModule;

//
// Connects the branches of one FlexRay channel. Unlike a passive wire, the star
// selects incoming activity and can isolate a branch.
//
// A signal arriving on one enabled branch reaches the other enabled branches
// after `forwardingDelay`. The star also admits contenders arriving within
// `setupWindow` of the first signal. It tracks the position within each frame
// and forwards `txUpdate` messages when a dynamic transmission ends early.
//
// With `initiallyAsleep = true` the star waits for a valid wakeup pattern on an
// enabled branch and then waits `wakeupReactionTime` before forwarding. To
// isolate or reconnect a branch, use the `set-branch-state` command in
// ~ScenarioManager with the module path, branch index and enabled flag.
//
// @see ~FlexRayPhy, ~FlexRayWire, ~WireJunction, ~ScenarioManager
//
simple FlexRayActiveStar extends SimpleModule
{
    parameters:
        bool initiallyAsleep = default(false); // Starts the star coupler in low-power sleep mode until woken by a valid wakeup pattern on an enabled branch.
        string disabledBranches = default(""); // Space-separated zero-based `branch[]` indices that start disabled.
        double forwardingDelay @unit(s) = default(100ns); // Internal propagation delay from ingress arrival to forwarding on other enabled branches.
        double setupWindow @unit(s) = default(500ns); // Contention admission window (up to `500ns`) following the first selected ingress for admitting concurrent contenders.
        double wakeupReactionTime @unit(s) = default(70us); // Delay (up to `70us`) after wakeup pattern detection before forwarding becomes enabled.
        @class(::inet::flexray::FlexRayActiveStar);
        @display("i=rodas/flexray_star");
        @signal[starWakeupDetected](type=long);
        @signal[starState](type=long);
        @signal[branchForwarded](type=cPacket);
        @signal[branchShortened](type=long);
        @signal[branchStateChanged](type=long);
        @statistic[branchStateChanged](record=vector?);
    gates:
        inout branch[]; // Bidirectional branch ports connecting to ~FlexRayPhy or ~FlexRayFaultLink segments via ~FlexRayWire.
}
