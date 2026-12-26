//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.mobility.sumo;

import inet.mobility.base.MobilityBase;

//
// Tracks one named SUMO vehicle in OMNeT++.
//
// At each SUMO step ~SumoScenarioManager supplies the position of the center of
// the front bumper, heading, velocity and longitudinal acceleration. This
// module converts the clockwise heading from north into the scene's yaw angle.
// SUMO already supplies Cartesian coordinates in metres, so
// `coordinateSystemModule` is empty.
//
// Applications can query the latest sample and the next traffic signal. A speed
// request or route change is queued through the manager. Read a later sample to
// observe the effect.
//
// @see ~SumoScenarioManager, ~SumoPedestrianMobility, ~SumoNodeManager, ~MobilityBase
//
simple SumoMobility extends MobilityBase
{
    parameters:
        bool updateDisplayStringIconRotation = default(false); // Rotate the icon with the projected SUMO heading.
        string sumoManagerModule; // Module path of the coordinating ~SumoScenarioManager
        string vehicleId; // Non-empty SUMO vehicle identifier bound to this mobility module
        double maxSpeed @unit(mps); // Finite nonnegative upper speed bound enforced at each step and used by the radio medium
        double initialX @unit(m); // Initial X coordinate used before a live SUMO vehicle sample is available
        double initialY @unit(m); // Initial Y coordinate used before a live SUMO vehicle sample is available
        double initialZ @unit(m) = 0m; // Initial Z coordinate (fixed at 0m for planar SUMO vehicle motion)
        double initialHeading @unit(deg) = default(0deg); // Initial INET yaw angle before the first SUMO sample is applied
        double initialElevation @unit(deg) = 0deg; // Initial pitch/elevation angle (fixed at 0deg)
        double initialBank @unit(deg) = 0deg; // Initial roll/bank angle (fixed at 0deg)
        coordinateSystemModule = ""; // Disabled because SUMO reports metric Cartesian coordinates
        @class(SumoMobility);
        @display("i=rodas/sumo_mobility");
}
