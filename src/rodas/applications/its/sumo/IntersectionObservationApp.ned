//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.applications.its.sumo;

import inet.common.SimpleModule;

//
// Looks up the traffic signal that controls a vehicle's intended movement.
//
// For `sourceStationId`, the receiver uses `mapemReceived` from ~MapemService
// to find the connection from `ingressLane` to `egressLane`. It looks up that
// signal group in `spatemReceived` from ~SpatemService. The map revisions must
// agree and the timing report must be no older than `maxSpatemAge`. Check the
// phase, earliest end time and age signals. A value of -1 indicates unavailable
// or stale information.
//
// With speed advice enabled, a red signal can limit the speed so that at
// constant speed the vehicle would reach the line no earlier than the minimum
// end of red. Green may start later. The advice ends if the approach no longer
// matches or timing becomes stale. Enable `observeVehicleLanes` on the SUMO
// manager.
//
// For comparison, `perfectTiming` reads the signal state and next switch
// directly from SUMO. SUMO still applies its own speed and car-following rules
// in both cases.
//
// @see ~MapemService, ~SpatemService, ~SumoIntersectionStateProvider
//
simple IntersectionObservationApp extends SimpleModule
{
    parameters:
        string mapemModule = default("^.mapem"); // Module path to the local ~MapemService receiving intersection topologies.
        string spatemModule = default("^.spatem"); // Module path to the local ~SpatemService receiving signal phase states.
        int sourceStationId; // ITS station ID of the target roadside unit whose MAPEM and SPATEM messages are observed.
        int ingressLane; // Ingress approach lane ID (1..254) of the observed intersection movement.
        int egressLane; // Egress departure lane ID (1..254) of the observed intersection movement.
        int utcOriginMilliseconds; // UTC timestamp in milliseconds since the start of the year corresponding to simulation time `t = 0`.
        double maxSpatemAge @unit(s) = default(300ms); // Maximum age after SPATEM publication before the observation expires as stale.
        bool speedAdviceEnabled = default(false); // Enable conservative red-phase speed advice.
        bool perfectTiming = default(false); // Use the simulator's true red-phase end instead of received messages.
        double approachSpeed @unit(mps) = default(13.89mps); // Free-flow speed threshold above which no restriction is needed.
        string mobilityModule = default("^.mobility"); // SUMO mobility of this vehicle.
        string managerModule = default("^.sumoManager"); // SUMO manager emitting completed steps.
        string lightId = default(""); // SUMO controller corresponding to the observed intersection.
        int linkIndex = default(-1); // SUMO link corresponding to the configured movement.
        @class(IntersectionObservationApp);
        @display("i=rodas/its_spat");
        @signal[movementPhase](type=long); // Observed `MovementPhase` code (0..9), or `-1` when no compatible fresh forecast is available.
        @signal[movementTimingBound](type=simtime_t); // Minimum phase end time as an absolute simulation time, or `-1s` when unavailable.
        @signal[movementObservationAge](type=simtime_t); // Elapsed time since SPATEM publication at observation, or `-1s` when unavailable.
        @signal[speedAdvice](type=double; unit=mps); // Requested speed cap, or -1 when advice is withdrawn.
        @statistic[movementPhase](record=vector; interpolationmode=sample-hold); // Recorded time series of observed movement phase codes.
        @statistic[movementTimingBound](record=vector; interpolationmode=sample-hold); // Recorded time series of minimum phase end-time bounds.
        @statistic[movementObservationAge](record=vector); // Recorded SPATEM observation ages.
        @statistic[speedAdvice](record=vector; interpolationmode=sample-hold);
}
