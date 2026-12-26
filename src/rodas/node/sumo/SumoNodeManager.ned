//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.node.sumo;

import inet.common.SimpleModule;

//
// Adds and removes network hosts as road users enter and leave SUMO.
//
// On each `stepCompleted` from ~SumoScenarioManager, the manager updates the
// parent's `vehicle[]` and `pedestrian[]` submodules. A road user without a
// host can still be present in SUMO.
//
// Select vehicles by ID, initial vehicle type and `equipmentRate`. The sample
// uses `equipmentSeed` and the vehicle ID, so changing entry order preserves
// the selection. To create pedestrian hosts, also enable `observePedestrians`
// on ~SumoScenarioManager.
//
// @see ~SumoScenarioManager, ~SumoMobility, ~SumoPedestrianMobility
//
simple SumoNodeManager extends SimpleModule
{
    parameters:
        string sumoManagerModule = default("^.sumoManager"); // Module path of the coordinating ~SumoScenarioManager
        string hostType = default(""); // Fully qualified NED type for vehicles with `vehicleId`, `sumoManagerModule`, and a ~SumoMobility submodule named `mobility` (empty disables vehicle hosts)
        string pedestrianHostType = default(""); // Fully qualified NED type for pedestrians with `personId`, `sumoManagerModule`, and a ~SumoPedestrianMobility submodule named `mobility` (empty disables pedestrian hosts)
        string pedestrianIds = default(""); // Space-separated allowlist of SUMO person IDs; empty accepts all observed pedestrians
        string vehicleIds = default(""); // Space-separated allowlist of SUMO vehicle IDs; empty accepts all vehicle IDs
        string vehicleTypeIds = default(""); // Space-separated allowlist of initial SUMO vehicle type IDs; empty accepts all types
        double equipmentRate = default(1); // Per-vehicle selection probability in [0, 1] applied after `vehicleIds` and `vehicleTypeIds` filtering
        int equipmentSeed = default(0); // Unsigned 32-bit seed combined with each vehicle ID for deterministic `equipmentRate` sampling
        @class(SumoNodeManager);
        @display("i=rodas/sumo_manager");
}
