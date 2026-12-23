//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.wireless.itsg5.osg;

import rodas.showcases.wireless.itsg5.ItsG5CamLoad;
import rodas.showcases.wireless.itsg5.ItsG5Load;
import rodas.showcases.wireless.itsg5.ItsG5Road;
import inet.visualizer.osg.physicallayer.MediumOsgVisualizer;
import inet.visualizer.osg.scene.NetworkNodeOsgVisualizer;
import rodas.visualizer.osg.sumo.SumoRoadNetworkOsgVisualizer;

network ItsG5RoadOsg extends ItsG5Road
{
    submodules:
        roadOsgVisualizer: SumoRoadNetworkOsgVisualizer;
        networkNodeVisualizer: NetworkNodeOsgVisualizer;
        mediumOsgVisualizer: MediumOsgVisualizer;
}

network ItsG5CamLoadOsg extends ItsG5CamLoad
{
    submodules:
        roadOsgVisualizer: SumoRoadNetworkOsgVisualizer;
        networkNodeVisualizer: NetworkNodeOsgVisualizer;
}

network ItsG5LoadOsg extends ItsG5Load
{
    submodules:
        roadOsgVisualizer: SumoRoadNetworkOsgVisualizer;
        networkNodeVisualizer: NetworkNodeOsgVisualizer;
}
