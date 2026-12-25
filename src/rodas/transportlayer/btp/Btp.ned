//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.transportlayer.btp;

import inet.common.SimpleModule;

//
// Routes messages between ITS services and ~GeoNetworking by destination port.
//
// The Basic Transport Protocol (BTP) uses the order of `localPorts` to match
// ports to gate pairs. For example, with `[2001, 2002]` a position report
// for port 2001 goes to `upperLayerOut[0]`. A warning for port 2002 goes
// to `upperLayerOut[1]`. Each service must bind its socket to the port at
// the index of its connected gates.
//
// On transmission, ~BtpReq selects ~BtpAHeader for interactive traffic or
// ~BtpBHeader for non-interactive traffic. On reception, BTP removes the
// header and supplies ~BtpInd to the service.
//
// @see ~CamService, ~DenmService, ~MapemService, ~SpatemService
//
simple Btp extends SimpleModule
{
    parameters:
        object localPorts = default([]); // Array of distinct 16-bit BTP port numbers (1..65535), one for each `upperLayerIn`/`upperLayerOut` gate pair.
        @class(Btp);
        @display("i=block/transport");
        @signal[packetDropped](type=inet::Packet); // Emitted when a packet has a missing/invalid BTP tag, unbound port, or malformed BTP header.
    gates:
        input upperLayerIn[]; // Incoming packets from upper-layer facilities services tagged with ~BtpReq.
        output upperLayerOut[]; // Outgoing decapsulated payloads delivered to the matching port's upper-layer gate with ~BtpInd.
        input lowerLayerIn; // Incoming GeoNetworking-decapsulated packets carrying ~BtpAHeader or ~BtpBHeader.
        output lowerLayerOut; // Outgoing BTP-encapsulated packets forwarded to ~GeoNetworking.
}
