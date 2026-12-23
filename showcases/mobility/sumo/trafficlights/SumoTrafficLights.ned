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
        @display("bgb=300,215");
    submodules:
        sumoManager: SumoScenarioManager {
            @display("p=35,20;is=s");
        }
        roadVisualizer: SumoRoadNetworkCanvasVisualizer {
            @display("p=95,20;is=s");
        }
        trafficVisualizer: SumoTrafficCanvasVisualizer {
            vehicleIcon = default("automotive/realistic/vehicle_s");
            @display("p=225,20;is=s");
        }
        lightVisualizer: SumoTrafficLightCanvasVisualizer {
            @display("p=270,20;is=s");
        }
}
