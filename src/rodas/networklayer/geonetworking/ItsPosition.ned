//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.networklayer.geonetworking;

import inet.common.SimpleModule;

//
// Gives the router and message services a common position and time reference.
//
// The module reads ~IMobility in scene coordinates and uses
// ~IGeographicCoordinateSystem to convert to WGS-84 latitude and longitude. It
// also supplies horizontal speed and heading clockwise from true north. The
// configured time origin converts simulation time to `TimestampIts` in
// milliseconds on the International Atomic Time (TAI) scale.
//
// @see ~GeoNetworking, ~CamService, ~DenmService, ~IMobility, ~IGeographicCoordinateSystem
//
simple ItsPosition extends SimpleModule
{
    parameters:
        string mobilityModule = default("^.mobility"); // Module path to the node's ~IMobility module supplying scene position and velocity.
        string coordinateSystemModule = default("^.^.coordinateSystem"); // Module path to the ~IGeographicCoordinateSystem converting between scene and WGS-84 coordinates.
        int epochMilliseconds = default(0); // Nonnegative TAI milliseconds elapsed since the ITS epoch (2004-01-01T00:00:00Z) at simulation time `t = 0`.
        @signal[positionSampledX](type=double); // Scene x coordinate (m) read from mobility during sample().
        @class(ItsPosition);
        @display("i=rodas/its_position");
}
