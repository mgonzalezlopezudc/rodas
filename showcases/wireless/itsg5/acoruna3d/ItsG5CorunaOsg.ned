//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.wireless.itsg5.acoruna3d;

import inet.visualizer.osg.scene.NetworkNodeOsgVisualizer;
import rodas.showcases.wireless.itsg5.acoruna.ItsG5Coruna;
import rodas.visualizer.osg.common.PacketExchangeOsgVisualizer;
import rodas.visualizer.osg.sumo.SumoRoadNetworkOsgVisualizer;

// The car, stops and radio obstacles belong to ItsG5Coruna. Switch between
// the canvas counters and the 3D scene in the same running simulation.
network ItsG5CorunaOsg extends ItsG5Coruna
{
    parameters:
        @display("bgb=1030,832,#f4f6f5");
    submodules:
        streets3d: SumoRoadNetworkOsgVisualizer {
            roadNetwork = parent.roads.roadNetwork;
            @display("p=120,778;is=vs");
        }
        car3d: NetworkNodeOsgVisualizer {
            @display("p=355,778;is=vs");
        }
        deliveries3d[2]: PacketExchangeOsgVisualizer {
            displayExchanges = default(true);
            startSignal = parent.camLinks[index].startSignal;
            endSignal = parent.camLinks[index].endSignal;
            receiverFilter = parent.camLinks[index].receiverFilter;
            fadeOutTime = default(parent.camLinks[index].fadeOutTime);
            lineColor = index == 0 ? "#0aebc9" : "#ff6112";
            @display("p=590,778,row,228;is=vs");
        }
}
