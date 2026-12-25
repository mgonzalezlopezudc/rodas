//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.mobility.sumo.roadside;

import rodas.mobility.sumo.SumoScenarioManager;
import inet.networklayer.configurator.ipv4.Ipv4NetworkConfigurator;
import inet.node.inet.AdhocHost;
import rodas.node.sumo.SumoNodeManager;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;
import inet.visualizer.canvas.linklayer.DataLinkCanvasVisualizer;
import inet.visualizer.canvas.scene.SceneCanvasVisualizer;
import rodas.visualizer.canvas.sumo.SumoRoadNetworkCanvasVisualizer;

network SumoRoadsideTelemetry
{
    parameters:
        @display("bgb=650,300,#f4f7fa,#b8c5d0,1");
    submodules:
        configurator: Ipv4NetworkConfigurator {
            @display("p=85,32;is=s");
        }
        radioMedium: Ieee80211ScalarRadioMedium {
            @display("p=245,32;is=s");
        }
        sumoManager: SumoScenarioManager {
            @display("p=405,32;is=s");
        }
        nodeManager: SumoNodeManager {
            hostType = default("rodas.showcases.mobility.sumo.dynamic.SumoAdhocHost");
            @display("p=565,32;is=s");
        }
        sceneVisualizer: SceneCanvasVisualizer {
            @display("p=125,245;is=s");
        }
        roadVisualizer: SumoRoadNetworkCanvasVisualizer {
            @display("p=325,245;is=s");
        }
        dataLinkVisualizer: DataLinkCanvasVisualizer {
            @display("p=525,245;is=s");
        }
        roadsideUnit: AdhocHost {
            @display("p=245,150;i=automotive/realistic/roadside");
        }
}
