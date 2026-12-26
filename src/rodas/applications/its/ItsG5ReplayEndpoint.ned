//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.applications.its;

import inet.common.SimpleModule;

//
// Replays a fixed stream of broadcasts directly above ~ItsG5Interface. Use this
// endpoint to examine channel access and congestion control without
// GeoNetworking or BTP headers.
//
// The application submits `packetCount` packets of fixed size. Traffic classes
// 0, 1, 2 and 3 select user priorities 7, 5, 3 and 1 respectively. Compare
// `submitted`, `transmitted` and `received` before interpreting
// `meanDeliveryDelay`. The `deferred` and `airtime` results describe access
// delays and time on the channel.
//
// @see ~ItsG5Interface, ~ItsG5Dcc
//
simple ItsG5ReplayEndpoint extends SimpleModule
{
    parameters:
        int packetCount = default(0); // Total number of broadcast workload packets to generate (0 disables generation).
        int payloadBytes @unit(B) = default(1200B); // Fixed payload length in bytes per generated packet (1..1400 B).
        double startTime @unit(s) = default(120ms); // Simulation time at which the first workload packet is emitted.
        double packetInterval @unit(s) = default(4ms); // Constant interval between consecutive generated packets.
        int trafficClass = default(2); // ITS-G5 traffic class (0..3) mapped to EDCA user priority (7, 5, 3, or 1).
        string radioModule; // Module path to the local radio monitored for `transmissionEnded` events and airtime.
        string channelAccessModule; // Module path to the MAC/DCC channel access module monitored for `dataTransmissionDeferred` signals.
        @class(ItsG5ReplayEndpoint);
        @display("i=rodas/its_perception");
    gates:
        input in; // Incoming packets received from the ~ItsG5Interface upper layer gate.
        output out; // Outgoing broadcast workload packets sent to the ~ItsG5Interface upper layer gate.
}
