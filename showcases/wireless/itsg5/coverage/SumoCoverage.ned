//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.wireless.itsg5.coverage;

import rodas.environment.sumo.SumoCoverageProbe;
import rodas.environment.sumo.SumoPhysicalEnvironment;
import rodas.mobility.sumo.SumoScenarioManager;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;

// Probe the loss models directly, without generating interfering radio traffic.
network SumoCoverage
{
    submodules:
        sumoManager: SumoScenarioManager;
        physicalEnvironment: SumoPhysicalEnvironment;
        radioMedium: Ieee80211ScalarRadioMedium;
        probe: SumoCoverageProbe;
}
