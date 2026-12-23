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
        physicalEnvironment: SumoPhysicalEnvironment;
        roadOsgVisualizer: SumoRoadNetworkOsgVisualizer;
        networkNodeVisualizer: NetworkNodeOsgVisualizer;
}

network ItsG5IntersectionOsg extends ItsG5Intersection
{
    submodules:
        physicalEnvironment: SumoPhysicalEnvironment;
        roadOsgVisualizer: SumoRoadNetworkOsgVisualizer;
        networkNodeVisualizer: NetworkNodeOsgVisualizer;
        lightOsgVisualizer: SumoTrafficLightOsgVisualizer;
}
