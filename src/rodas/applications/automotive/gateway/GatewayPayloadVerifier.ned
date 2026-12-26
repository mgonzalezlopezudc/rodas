//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.applications.automotive.gateway;

import inet.common.SimpleModule;

// Checks the Ethernet payload length, zero padding and optional constant
// data bytes. Logs the eight useful bytes at reception for trace comparisons.
simple GatewayPayloadVerifier extends SimpleModule
{
    parameters:
        int expectedByte = default(170); // Set to -1 to allow changing data.
        @class(::inet::automotive::GatewayPayloadVerifier);
        @display("i=rodas/probe_recorder");
        @signal[payloadVerified](type=long); // Details carry the verified Ethernet payload packet.
        @statistic[payloadVerified](record=count);
    gates:
        input in;
}
