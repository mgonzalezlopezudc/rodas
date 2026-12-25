//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.mobility.sumo.basic;

import rodas.mobility.sumo.SumoScenarioManager;
import inet.networklayer.configurator.ipv4.Ipv4NetworkConfigurator;
import inet.node.inet.AdhocHost;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;
import inet.visualizer.canvas.scene.SceneCanvasVisualizer;
import rodas.visualizer.canvas.sumo.SumoRoadNetworkCanvasVisualizer;
import rodas.visualizer.canvas.sumo.traffic.SumoTrafficCanvasVisualizer;

network SumoVehicles
{
    parameters:
        @display("bgb=1060,210,#f4f7fa,#b8c5d0,1");
    submodules:
        configurator: Ipv4NetworkConfigurator {
            @display("p=90,38");
        }
        radioMedium: Ieee80211ScalarRadioMedium {
            @display("p=260,38");
        }
        sumoManager: SumoScenarioManager {
            @display("p=430,38");
        }
        sceneVisualizer: SceneCanvasVisualizer {
            @display("p=605,38");
        }
        roadVisualizer: SumoRoadNetworkCanvasVisualizer {
            @display("p=785,38");
        }
        trafficVisualizer: SumoTrafficCanvasVisualizer {
            vehicleIcon = default("automotive/realistic/vehicle_s");
            @display("p=965,38");
        }
        lead: AdhocHost {
            @display("p=630,135;i=automotive/realistic/vehicle");
        }
        follow: AdhocHost {
            @display("p=430,135;i=automotive/realistic/vehicle");
        }
}
