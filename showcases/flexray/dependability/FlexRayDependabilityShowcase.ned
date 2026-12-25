//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.flexray.dependability;

import rodas.applications.flexray.measurement.FlexRayEventRecorder;
import inet.common.scenario.ScenarioManager;
import rodas.linklayer.flexray.FlexRayClusterConfiguration;
import rodas.node.flexray.FlexRayNode;
import rodas.physicallayer.wired.flexray.FlexRayActiveStar;
import rodas.physicallayer.wired.flexray.FlexRayFaultLink;
import rodas.physicallayer.wired.flexray.FlexRayWire;

// Symmetric 3-ECU dual active-star FlexRay topology with link/star fault injection on ECU 2.
network FlexRayDependabilityShowcase
{
    parameters:
        @display("bgb=720,500,#f4f7fa,#b8c5d0,1");
    submodules:
        configuration: FlexRayClusterConfiguration {
            @display("p=100,55");
        }
        scenarioManager: ScenarioManager {
            @display("p=360,55");
        }
        recorder: FlexRayEventRecorder {
            @display("p=620,55");
        }
        node[3]: FlexRayNode {
            configurationModule = "^.configuration";
            hasChannelA = true;
            hasChannelB = true;
            initiallyAwake = true;
            @display("p=105,250,column,85");
        }
        starA: FlexRayActiveStar {
            initiallyAsleep = false;
            forwardingDelay = 100ns;
            @display("p=350,150");
        }
        starB: FlexRayActiveStar {
            initiallyAsleep = false;
            forwardingDelay = 100ns;
            @display("p=350,390");
        }
        faultLinkA: FlexRayFaultLink {
            initiallyEnabled = true;
            @display("p=600,245");
        }
        faultLinkB: FlexRayFaultLink {
            initiallyEnabled = true;
            @display("p=600,365");
        }
    connections allowunconnected:
        for i = 0..1 {
            node[i].channelA <--> FlexRayWire { delay = 75ns; } <--> starA.branch++;
            node[i].channelB <--> FlexRayWire { delay = 75ns; } <--> starB.branch++;
        }
        starA.branch++ <--> FlexRayWire { delay = 0s; } <--> faultLinkA.port++;
        faultLinkA.port++ <--> FlexRayWire { delay = 75ns; } <--> node[2].channelA;
        starB.branch++ <--> FlexRayWire { delay = 0s; } <--> faultLinkB.port++;
        faultLinkB.port++ <--> FlexRayWire { delay = 75ns; } <--> node[2].channelB;
}
