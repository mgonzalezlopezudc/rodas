//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.wireless.sumobuildings;

import inet.environment.common.PhysicalEnvironment;
import inet.networklayer.configurator.ipv4.Ipv4NetworkConfigurator;
import inet.node.inet.AdhocHost;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;
import inet.visualizer.canvas.environment.PhysicalEnvironmentCanvasVisualizer;

network SumoBuildings
{
    parameters:
        @display("bgb=640,235,#f4f7fa,#b8c5d0,1");
    submodules:
        configurator: Ipv4NetworkConfigurator {
            @display("p=335,50");
        }
        physicalEnvironment: PhysicalEnvironment {
            @display("p=335,155");
        }
        radioMedium: Ieee80211ScalarRadioMedium {
            @display("p=525,50");
        }
        environmentVisualizer: PhysicalEnvironmentCanvasVisualizer {
            @display("p=525,155");
        }
        sender: AdhocHost {
            @display("p=55,80");
        }
        receiver: AdhocHost {
            @display("p=150,80");
        }
}
