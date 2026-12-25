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
        roadOsgVisualizer: SumoRoadNetworkOsgVisualizer {
            @display("p=290,105;is=vs");
        }
        networkNodeVisualizer: NetworkNodeOsgVisualizer {
            @display("p=505,105;is=vs");
        }
        mediumOsgVisualizer: MediumOsgVisualizer {
            @display("p=715,105;is=vs");
        }
}

network ItsG5CamLoadOsg extends ItsG5CamLoad
{
    submodules:
        roadOsgVisualizer: SumoRoadNetworkOsgVisualizer {
            @display("p=290,105;is=vs");
        }
        networkNodeVisualizer: NetworkNodeOsgVisualizer {
            @display("p=505,105;is=vs");
        }
}

network ItsG5LoadOsg extends ItsG5Load
{
    parameters:
        @display("bgb=285,155,#f4f7fa,#b8c5d0,1");
    submodules:
        roadOsgVisualizer: SumoRoadNetworkOsgVisualizer {
            @display("p=190,45;is=vs");
        }
        networkNodeVisualizer: NetworkNodeOsgVisualizer {
            @display("p=190,100;is=vs");
        }
}
