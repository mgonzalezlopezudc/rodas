//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.tests.flexray;

import rodas.linklayer.flexray.contract.IFlexRayHost;

// Host endpoint supplied by the standalone protocol fixtures.
simple FlexRayTestHost like IFlexRayHost
{
    parameters:
        @class(::inet::flexray::FlexRayTestHost);
        @signal[packetReceivedFromLower](type=inet::Packet);
    gates:
        input flexrayIn;
        output flexrayOut;
}
