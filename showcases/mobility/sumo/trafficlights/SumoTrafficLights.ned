//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.mobility.sumo.trafficlights;

import rodas.mobility.sumo.SumoScenarioManager;
import rodas.visualizer.canvas.sumo.SumoRoadNetworkCanvasVisualizer;
import rodas.visualizer.canvas.sumo.traffic.SumoTrafficCanvasVisualizer;
import rodas.visualizer.canvas.sumo.traffic.SumoTrafficLightCanvasVisualizer;

network SumoTrafficLights
{
    parameters:
        @display("bgb=560,310,#edf2eb,#aab6ab");
    submodules:
        sumoManager: SumoScenarioManager {
            @display("p=475,40;is=s");
        }
        roadVisualizer: SumoRoadNetworkCanvasVisualizer {
            @display("p=475,110;is=s");
        }
        trafficVisualizer: SumoTrafficCanvasVisualizer {
            vehicleIcon = default("automotive/realistic/vehicle_s");
            @display("p=475,180;is=s");
        }
        lightVisualizer: SumoTrafficLightCanvasVisualizer {
            @display("p=475,250;is=s");
        }
}
