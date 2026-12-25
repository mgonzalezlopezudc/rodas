//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.mobility.sumo.crossing;

import inet.networklayer.configurator.ipv4.Ipv4NetworkConfigurator;
import inet.node.inet.AdhocHost;
import rodas.node.sumo.SumoNodeManager;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;

network SumoPedestrianBeaconCrossing extends SumoPedestrianCrossing
{
    parameters:
        @display("bgb=720,455,#edf2eb,#aab6ab");
    submodules:
        configurator: Ipv4NetworkConfigurator {
            @display("p=635,40;is=s");
        }
        radioMedium: Ieee80211ScalarRadioMedium {
            @display("p=635,110;is=s");
        }
        nodeManager: SumoNodeManager {
            pedestrianHostType = default("rodas.showcases.mobility.sumo.crossing.SumoPedestrianHost");
            @display("p=635,180;is=s");
        }
        roadsideUnit: AdhocHost {
            @display("p=195,315;i=automotive/realistic/roadside");
        }
}
