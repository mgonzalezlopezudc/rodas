//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.applications.automotive.vehicle;

import inet.common.SimpleModule;

// Forward CAN ID 0x100 or a decapsulated eight-byte Ethernet command to
// each outgoing path. Replication happens at the application layer.
simple VehicleCommandAdapter extends SimpleModule
{
    parameters:
        bool authenticated = default(false); // Distinguish authenticated brake bytes from Profile 5 in traces
        bool canInput = default(true);
        int commandBytes @unit(B) = default(8B); // Exact length on CAN, minimum on Ethernet
        @class(::inet::automotive::VehicleCommandAdapter);
        @display("i=rodas/automotive_gateway");
    gates:
        input in;
        output out[];
}

// A completed LIN frame creates one telemetry packet on a dedicated link.
simple LinTelemetry extends SimpleModule
{
    parameters:
        string sourceModule = default("^.master"); // Bus or cluster that emits linFrame
        @class(::inet::automotive::LinTelemetry);
        @display("i=rodas/lin_app");
    gates:
        output out;
}
