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
    parameters:
        @display("bgb=795,205,#f4f7fa,#b8c5d0,1");
    submodules:
        sumoManager: SumoScenarioManager {
            @display("p=100,85");
        }
        physicalEnvironment: SumoPhysicalEnvironment {
            @display("p=300,85");
        }
        radioMedium: Ieee80211ScalarRadioMedium {
            @display("p=500,85");
        }
        probe: SumoCoverageProbe {
            @display("p=700,85");
        }
}
