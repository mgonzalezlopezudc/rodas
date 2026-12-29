// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.cellularexamples.fleet;

import inet.mobility.single.BonnMotionMobility;
import inet.networklayer.common.InterfaceTable;
import inet.node.ethernet.Eth10G;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;
import rodas.cellular.FleetEndpoint;
import rodas.cellular.FleetRadio;
import rodas.cellular.FleetTrace;
import rodas.linklayer.ieee80211.ItsG5Interface;
import simu5g.nodes.MecHost;
import simu5g.simulations.nr.networks.MultiCell_Standalone;

module FleetCar
{
    parameters:
        @networkNode;
    submodules:
        mobility: BonnMotionMobility;
        interfaceTable: InterfaceTable;
        wlan: ItsG5Interface {
            interfaceTableModule = absPath("^.interfaceTable");
            radio.antenna.mobilityModule = "^.^.^.mobility";
            dcc.globalBusyRatioModule = "";
        }
        app[1]: FleetEndpoint {
            direct = true;
        }
    connections allowunconnected:
        wlan.upperLayerOut --> app[0].socketIn;
        wlan.upperLayerIn <-- app[0].socketOut;
}

network RoadBroadcast
{
    parameters:
        int cars;
    submodules:
        radioMedium: Ieee80211ScalarRadioMedium;
        trace: FleetTrace {
            direct = true;
        }
        car[cars]: FleetCar;
}

network RoadCellular extends MultiCell_Standalone
{
    parameters:
        bool edgeHost = default(false);
    submodules:
        trace: FleetTrace;
        mecHost: MecHost if edgeHost;
    connections:
        mecHost.ppp++ <--> Eth10G <--> iUpf.pppg++ if edgeHost;
}

network RoadDirect
{
    submodules:
        pool: FleetRadio;
}
