//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.mobility.sumo.shadowing;

import inet.environment.common.PhysicalEnvironment;
import rodas.showcases.mobility.sumo.roadside.SumoRoadsideTelemetry;
import inet.visualizer.canvas.environment.PhysicalEnvironmentCanvasVisualizer;

network SumoBuildingShadow extends SumoRoadsideTelemetry
{
    parameters:
        @display("bgb=650,380,#f4f7fa,#b8c5d0,1");
    submodules:
        physicalEnvironment: PhysicalEnvironment {
            @display("p=165,320;is=s");
        }
        environmentVisualizer: PhysicalEnvironmentCanvasVisualizer {
            @display("p=485,320;is=s");
        }
}
