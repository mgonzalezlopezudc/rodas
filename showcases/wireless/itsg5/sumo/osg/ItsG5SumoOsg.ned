//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.wireless.itsg5.sumo.osg;

import rodas.showcases.wireless.itsg5.sumo.ItsG5Intersection;
import rodas.showcases.wireless.itsg5.sumo.ItsG5Sumo;
import rodas.environment.sumo.SumoPhysicalEnvironment;
import inet.visualizer.osg.scene.NetworkNodeOsgVisualizer;
import rodas.visualizer.osg.sumo.SumoRoadNetworkOsgVisualizer;
import rodas.visualizer.osg.sumo.traffic.SumoTrafficLightOsgVisualizer;

network ItsG5SumoOsg extends ItsG5Sumo
{
    submodules:
        physicalEnvironment: SumoPhysicalEnvironment {
            @display("p=155,410;is=vs");
        }
        roadOsgVisualizer: SumoRoadNetworkOsgVisualizer {
            @display("p=415,410;is=vs");
        }
        networkNodeVisualizer: NetworkNodeOsgVisualizer {
            @display("p=675,410;is=vs");
        }
}

network ItsG5IntersectionOsg extends ItsG5Intersection
{
    submodules:
        physicalEnvironment: SumoPhysicalEnvironment {
            @display("p=155,530;is=vs");
        }
        roadOsgVisualizer: SumoRoadNetworkOsgVisualizer {
            @display("p=415,530;is=vs");
        }
        networkNodeVisualizer: NetworkNodeOsgVisualizer {
            @display("p=675,530;is=vs");
        }
        lightOsgVisualizer: SumoTrafficLightOsgVisualizer {
            @display("p=675,445;is=vs");
        }
}
