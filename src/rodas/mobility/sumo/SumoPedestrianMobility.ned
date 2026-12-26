//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.mobility.sumo;

import inet.mobility.base.MobilityBase;

//
// Tracks one named pedestrian in SUMO. Enable `observePedestrians` on
// ~SumoScenarioManager.
//
// Each traffic step supplies Cartesian coordinates in metres, a heading and a
// walking velocity. The module converts the clockwise heading from north into
// the scene's yaw angle. It reports zero acceleration. SUMO already supplies
// the scene coordinates, so `coordinateSystemModule` is empty.
//
// @see ~SumoScenarioManager, ~SumoMobility, ~SumoNodeManager, ~MobilityBase
//
simple SumoPedestrianMobility extends MobilityBase
{
    parameters:
        bool updateDisplayStringIconRotation = default(false); // Rotate the icon with the projected SUMO heading.
        string sumoManagerModule; // Module path of the coordinating ~SumoScenarioManager (must enable observePedestrians)
        string personId; // Non-empty SUMO person identifier bound to this mobility module
        double maxSpeed @unit(mps); // Finite nonnegative upper speed bound enforced at each step and used by the radio medium
        double initialX @unit(m) = default(0m); // Initial X coordinate used before a live SUMO pedestrian sample is available
        double initialY @unit(m) = default(0m); // Initial Y coordinate used before a live SUMO pedestrian sample is available
        double initialZ @unit(m) = default(0m); // Initial Z coordinate used before a live SUMO pedestrian sample is available
        double initialHeading @unit(deg) = default(0deg); // Initial INET yaw angle before the first SUMO sample is applied
        double initialElevation @unit(deg) = 0deg; // Initial pitch/elevation angle (fixed at 0deg)
        double initialBank @unit(deg) = 0deg; // Initial roll/bank angle (fixed at 0deg)
        coordinateSystemModule = ""; // Disabled because SUMO reports metric Cartesian coordinates
        @class(SumoPedestrianMobility);
        @display("i=rodas/sumo_mobility");
}
