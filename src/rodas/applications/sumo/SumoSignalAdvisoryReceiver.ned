//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.applications.sumo;

import inet.applications.udpapp.UdpSink;

//
// Checks whether a vehicle could reach the stop line before the current green
// phase ends. Enable `observeVehicleLanes` and `observeTrafficLightTiming` on
// ~SumoScenarioManager.
//
// The UDP receiver compares each ~SumoSignalAdvisory with the next signal
// reported by ~SumoMobility. The controller ID must match, the indication must
// be priority green (`G`), the advice must be within `maximumAge` and
// `nextSwitch` must still be in the future.
//
// With `respondToAdvisory` enabled and no active override, the receiver
// requests `advisorySpeed` only if that speed would cover the remaining
// distance in time. SUMO regains speed control after `holdTime` or when the
// node stops or crashes.
//
// @see ~UdpSink, ~SumoSignalAdvisory, ~SumoSignalAdvisorySender, ~SumoMobility
//
simple SumoSignalAdvisoryReceiver extends UdpSink
{
    parameters:
        string mobilityModule = default("^.mobility"); // Module path of the local vehicle's ~SumoMobility submodule
        bool respondToAdvisory = default(true); // Whether qualifying signal advisories trigger a temporary speed override
        double advisorySpeed @unit(mps); // Positive target speed requested when the vehicle can clear the green phase in time
        double maximumAge @unit(s); // Nonnegative maximum allowed age of an incoming advisory relative to simulation time
        double holdTime @unit(s); // Positive duration for which `advisorySpeed` is held before releasing speed control to SUMO
        @class(SumoSignalAdvisoryReceiver);
        @display("i=rodas/its_spat");
}
