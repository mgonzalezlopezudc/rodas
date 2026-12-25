//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.mobility.sumo.crossing;

import rodas.showcases.mobility.sumo.trafficlights.SumoTrafficLights;
import inet.visualizer.canvas.scene.SceneCanvasVisualizer;

network SumoPedestrianCrossing extends SumoTrafficLights
{
    parameters:
        @display("bgb=560,455,#edf2eb,#aab6ab");
    submodules:
        sceneVisualizer: SceneCanvasVisualizer {
            @display("p=475,320;is=s");
        }
}
