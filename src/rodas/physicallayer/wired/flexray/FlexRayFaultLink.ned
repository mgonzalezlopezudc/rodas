//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.physicallayer.wired.flexray;

import inet.physicallayer.wired.common.WireJunction;

//
// Injects an outage or a single corrupted bit on a FlexRay path.
//
// Connect `port[0]` and `port[1]` between two ~FlexRayWire segments. The link
// tracks transmissions like ~WireJunction and forwards `txUpdate` messages when
// a transmission ends early.
//
// Use `set-link-state` in ~ScenarioManager to block or restore new
// transmissions. To corrupt just one frame, use `corrupt-next-frame` with the
// module path, `ingressPort` (0 or 1) and `bitIndex`. The link flips that bit
// in the next encoded frame arriving at the selected port.
//
// @see ~WireJunction, ~FlexRayWire, ~FlexRayActiveStar, ~FlexRayPhy, ~ScenarioManager
//
simple FlexRayFaultLink extends WireJunction
{
    parameters:
        bool initiallyEnabled = default(true); // Initial link forwarding state (`true` forwards signals; `false` drops new transmissions).
        @class(::inet::flexray::FlexRayFaultLink);
        @display("i=rodas/fault_link");
        @signal[linkStateChanged](type=long);
        @signal[frameCorrupted](type=long);
        @statistic[linkStateChanged](record=vector?);
        @statistic[frameCorrupted](record=vector?);
}
