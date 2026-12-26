//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.applications.its;

import inet.common.SimpleModule;

//
// Reports the signal phase and timing at an intersection in a Signal Phase and Timing Extended
// Message (SPATEM). A vehicle uses the lane connections in a matching map from
// ~MapemService to find the signal group for its turn.
//
// Each `publish()` call encodes and sends one ~SpatemPacket by BTP-B port 2004
// and ~GeoNetworking Single-Hop Broadcast. A receiving service emits
// `spatemReceived` for local observers such as ~IntersectionObservationApp.
//
// @see ~SpatemPacket, ~MapemService, ~IntersectionObservationApp, ~SumoIntersectionStateProvider, ~Btp
//
simple SpatemService extends SimpleModule
{
    parameters:
        int stationId; // Originating 32-bit RSU ITS station identifier stamped into published SPATEM PDUs.
        @class(SpatemService);
        @display("i=rodas/its_spat");
        @signal[spatemSubmitted](type=inet::Packet); // Emitted whenever a SPATEM packet is submitted to BTP.
        @signal[spatemReceived](type=inet::Packet); // Emitted with an `InfrastructureMessageIndication<its::Spatem>` details object upon valid reception.
        @statistic[spatemSubmitted](record=count); // Total number of SPATEM packets submitted to BTP.
        @statistic[spatemReceived](record=count); // Total number of valid SPATEM packets received.
    gates:
        input lowerLayerIn; // Incoming SPATEM packets delivered by ~Btp on port 2004.
        output lowerLayerOut; // Outgoing SPATEM packets submitted to ~Btp on port 2004.
}
