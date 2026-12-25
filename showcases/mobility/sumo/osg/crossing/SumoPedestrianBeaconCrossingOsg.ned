//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.mobility.sumo.osg.crossing;

import rodas.showcases.mobility.sumo.crossing.SumoPedestrianBeaconCrossing;
import inet.visualizer.osg.scene.NetworkNodeOsgVisualizer;
import rodas.visualizer.osg.sumo.SumoRoadNetworkOsgVisualizer;
import rodas.visualizer.osg.sumo.traffic.SumoTrafficLightOsgVisualizer;
import rodas.visualizer.osg.sumo.traffic.SumoTrafficOsgVisualizer;

network SumoPedestrianBeaconCrossingOsg extends SumoPedestrianBeaconCrossing
{
    parameters:
        @display("bgb=735,455,#edf2eb,#aab6ab");
    submodules:
        roadOsgVisualizer: SumoRoadNetworkOsgVisualizer {
            @display("p=635,250;is=s");
        }
        trafficOsgVisualizer: SumoTrafficOsgVisualizer {
            @display("p=635,320;is=s");
        }
        lightOsgVisualizer: SumoTrafficLightOsgVisualizer {
            @display("p=635,390;is=s");
        }
        networkNodeVisualizer: NetworkNodeOsgVisualizer {
            @display("p=475,390;is=s");
        }
}
