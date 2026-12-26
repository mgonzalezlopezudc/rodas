//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.applications.its.sumo;

import inet.common.SimpleModule;

//
// Requests a lower speed in SUMO when a vehicle receives a hazard warning from
// ~DenmService.
//
// With `respondToHazard` enabled, the first accepted hazard triggers a request
// for `warningSpeed` through ~SumoMobility. Use `aheadOnly` to require the
// event to be ahead in the vehicle's approach corridor. Each originator and
// sequence number identifies a separate event.
//
// The application keeps its speed request until the last active reaction ends.
// A positive `releaseDelay` starts at first acceptance of that event. With
// `releaseOnCancelOrExpire`, cancellation or expiry removes only the
// corresponding event. Another application's speed limit can still apply.
//
// Compare `hazardReceptionDelay` with `hazardResponseDelay`. Both start at
// event detection. The first ends when the application accepts the warning. The
// second ends at the first observed speed decrease if the initial speed
// exceeded the requested limit.
//
// @see ~DenmService, ~SumoMobility, ~IntersectionObservationApp
//
simple DenmHazardResponseApp extends SimpleModule
{
    parameters:
        string denmModule = default("^.denm"); // Module path to the local ~DenmService receiving hazard notifications.
        string mobilityModule = default("^.mobility"); // Module path to the bound ~SumoMobility module.
        string positionModule = default("^.position"); // Geographic conversion and ITS time origin.
        bool aheadOnly = default(false); // Accept events ahead of the vehicle at reception, within the lateral tolerance.
        double lateralTolerance @unit(m) = default(5m); // Half-width of the straight approach corridor.
        bool respondToHazard = default(true); // Enables requesting `warningSpeed` in SUMO upon receiving an active DENM.
        double warningSpeed @unit(mps) = default(16.67mps); // Target vehicle speed requested from SUMO while the hazard reaction is active.
        double releaseDelay @unit(s) = default(0s); // Optional positive duration after which speed control is released; 0 disables timed release.
        bool releaseOnCancelOrExpire = default(true); // Removes only the matching action on cancellation or expiry.
        @class(DenmHazardResponseApp);
        @display("i=rodas/its_denm");
        @signal[hazardReactionTriggered](type=double); // Emitted with the requested `warningSpeed` when a DENM triggers speed adaptation.
        @signal[hazardReactionCleared](type=long); // Emitted with 1 when the active DENM speed adaptation is released.
        @signal[vehicleSpeed](type=double); // Emitted with the vehicle scalar speed in m/s on each mobility state change.
        @signal[hazardReceptionDelay](type=simtime_t); // Time from detection to local acceptance of a new hazard.
        @signal[hazardResponseDelay](type=simtime_t); // Time from detection to the first observed speed decrease for this hazard.
        @signal[activeHazards](type=long); // Number of hazards currently keeping this speed request active.
        @statistic[hazardReceptionDelay](unit=s; record=vector,mean); // Detection to first accepted warning per reaction.
        @statistic[hazardResponseDelay](unit=s; record=vector,mean); // Detection to first observed decrease after the request.
        @statistic[activeHazards](record=vector,max); // Number of simultaneous reactions.
        @statistic[hazardReactionTriggered](record=count,vector); // Speed requests when the active hazard count rises from zero.
        @statistic[hazardReactionCleared](record=count); // Number of times the last active hazard cleared.
        @statistic[vehicleSpeed](record=vector; interpolationmode=linear); // Vehicle speed trajectory sampled from SUMO mobility updates.
}
