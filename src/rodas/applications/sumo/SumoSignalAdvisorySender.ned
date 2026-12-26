//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.applications.sumo;

import inet.applications.udpapp.UdpBasicApp;

//
// Broadcasts the state and next scheduled change of one SUMO traffic light over
// UDP.
//
// Add `controllerId` to `trafficLightIds` on ~SumoScenarioManager and enable
// `observeTrafficLightTiming`. At each send time the application reads the
// latest snapshot. It sends a ~SumoSignalAdvisory only if both the signal state
// and the time of the next change are available.
//
// @see ~UdpBasicApp, ~SumoSignalAdvisory, ~SumoSignalAdvisoryReceiver, ~SumoScenarioManager
//
simple SumoSignalAdvisorySender extends UdpBasicApp
{
    parameters:
        string sumoManagerModule; // Module path of the coordinating ~SumoScenarioManager
        string controllerId; // SUMO traffic light controller ID to sample and broadcast (must appear in `trafficLightIds`)
        @class(SumoSignalAdvisorySender);
        @display("i=rodas/its_spat");
}
