//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.mobility.sumo.dynamic;

import rodas.mobility.sumo.SumoScenarioManager;
import rodas.node.sumo.SumoNodeManager;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;
import inet.visualizer.canvas.scene.SceneCanvasVisualizer;
import rodas.visualizer.canvas.sumo.SumoRoadNetworkCanvasVisualizer;

network SumoDynamicVehicles
{
    parameters:
        @display("bgb=1060,190,#f4f7fa,#b8c5d0,1");
    submodules:
        radioMedium: Ieee80211ScalarRadioMedium {
            @display("p=110,38");
        }
        sumoManager: SumoScenarioManager {
            @display("p=320,38");
        }
        nodeManager: SumoNodeManager {
            hostType = default("rodas.showcases.mobility.sumo.dynamic.SumoBroadcastHost");
            @display("p=530,38");
        }
        sceneVisualizer: SceneCanvasVisualizer {
            @display("p=740,38");
        }
        roadVisualizer: SumoRoadNetworkCanvasVisualizer {
            @display("p=950,38");
        }
}
