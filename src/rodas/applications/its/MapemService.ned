//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.applications.its;

import inet.common.SimpleModule;

//
// Publishes the layout of an intersection in a Map Data Extended Message (MAPEM).
// The map tells a vehicle which signal group controls a movement from an
// incoming lane to an outgoing lane.
//
// The publisher encodes the layout in ~MapemPacket and sends it every
// `repeatInterval` by BTP-B port 2003 and ~GeoNetworking Single-Hop Broadcast.
// On reception it emits `mapemReceived`. An ~IntersectionObservationApp can
// combine this map with the current signal state from ~SpatemService.
//
// @see ~MapemPacket, ~SpatemService, ~IntersectionObservationApp, ~SumoIntersectionStateProvider, ~Btp
//
simple MapemService extends SimpleModule
{
    parameters:
        int stationId; // Originating 32-bit RSU ITS station identifier stamped into published MAPEM PDUs.
        double repeatInterval @unit(s) = default(1s); // Period between repeated transmissions of the active intersection topology.
        @class(MapemService);
        @display("i=rodas/its_map");
        @signal[mapemSubmitted](type=inet::Packet); // Emitted whenever a MAPEM packet is submitted to BTP.
        @signal[mapemReceived](type=inet::Packet); // Emitted with an `InfrastructureMessageIndication<its::Mapem>` details object upon valid reception.
        @statistic[mapemSubmitted](record=count); // Total number of MAPEM packets submitted to BTP.
        @statistic[mapemReceived](record=count); // Total number of valid MAPEM packets received.
    gates:
        input lowerLayerIn; // Incoming MAPEM packets delivered by ~Btp on port 2003.
        output lowerLayerOut; // Outgoing MAPEM packets submitted to ~Btp on port 2003.
}
