//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.mobility.sumo;

import inet.common.SimpleModule;

//
// Keeps the OMNeT++ network and SUMO traffic simulation on the same timeline.
//
// Use TraCI to run SUMO as a separate process or the embedded backend to run it
// in this process. The manager opens one session per process. SUMO must start
// at zero and use a positive step length in whole milliseconds.
//
// At each boundary the manager advances SUMO, checks the observations and saves
// one snapshot. It updates ~SumoMobility and ~SumoPedestrianMobility, emits
// `stepCompleted` and then submits queued speed, route and signal commands. A
// speed request submitted at this boundary can first affect a later snapshot.
//
// Enable the observations needed by your application, such as pedestrians,
// vehicle types, lanes, traffic lights or detectors.
//
// @see ~SumoMobility, ~SumoPedestrianMobility, ~SumoNodeManager, ~SumoPhysicalEnvironment
//
simple SumoScenarioManager extends SimpleModule
{
    parameters:
        string backend @enum("traci","embedded") = default("traci"); // "traci" starts a separate SUMO process. "embedded" runs SUMO in the simulator process via libsumo.
        string sumoExecutable = default("sumo"); // Headless SUMO executable path or name for the TraCI backend (resolved via PATH if no directory is given)
        string sumoConfiguration; // Path to the SUMO .sumocfg file, resolved relative to the simulation working directory
        int sumoSeed = default(42); // Random seed passed to SUMO
        int traciPort = default(0); // TCP port for the TraCI connection; 0 selects an available ephemeral port automatically
        @signal[phaseSubmitted](type=long);
        @signal[phaseDiscarded](type=long);
        @statistic[phaseSubmitted](record=count,vector);
        @statistic[phaseDiscarded](record=count,vector);
        int initialTrafficLightPhase = default(-1); // Optional starting phase for all observed lights, before the first step
        string trafficLightIds = default(""); // Space-separated SUMO traffic light controller IDs sampled at each step
        bool observeVehicleLanes = default(false); // Enables sampling of each vehicle's current edge, lane, lane position, and next controlled signal
        bool observePedestrians = default(false); // Enables sampling of active pedestrian poses and person departure/arrival events
        bool observeTrafficLightTiming = default(false); // Enables sampling of the active program, phase index, and next switch time for controllers in trafficLightIds
        string laneAreaDetectorIds = default(""); // Space-separated SUMO E2 lane-area detector IDs whose vehicle and halting counts are sampled at each step
        @class(SumoScenarioManager);
        @signal[stepCompleted](type=simtime_t);
        @display("i=rodas/sumo_manager");
}
