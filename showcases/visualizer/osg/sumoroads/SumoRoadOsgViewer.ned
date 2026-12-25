//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.visualizer.osg.sumoroads;

import rodas.visualizer.osg.sumo.SumoRoadNetworkOsgVisualizer;

network SumoRoadOsgViewer
{
    parameters:
        @display("bgb=300,200,#f4f7fa,#b8c5d0,1");
    submodules:
        roadVisualizer: SumoRoadNetworkOsgVisualizer {
            @display("p=150,85");
        }
}
