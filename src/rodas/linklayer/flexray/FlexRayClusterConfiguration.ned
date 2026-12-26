//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.linklayer.flexray;

import inet.common.SimpleModule;

//
// Reads the XML schedule shared by a group of FlexRay nodes.
//
// At initialization the module checks that each segment fits in the cycle, a
// static frame fits in its slot, key slots have unique owners and transmit
// assignments do not overlap. Both ~FlexRayController and ~FlexRayDemoApp use
// this schedule.
//
// The supported timing profile uses 10 Mbit/s, a nominal 25 ns oscillator tick
// (microtick) and a 1 µs schedule tick (macrotick). Several nodes contribute to
// distributed time-triggered synchronization (TT-D). Each controller corrects
// its own clock.
//
// @see ~FlexRayController, ~FlexRayNode, ~FlexRayDemoApp
//
simple FlexRayClusterConfiguration extends SimpleModule
{
    parameters:
        xml schedule; // XML `<cluster>` configuration document defining global cycle parameters, `<node>` settings, and `<transmit>` buffer assignments.
        @class(flexray::FlexRayClusterConfiguration);
        @display("i=rodas/flexray_config");
}
