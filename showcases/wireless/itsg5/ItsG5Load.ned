//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.wireless.itsg5;

import rodas.applications.its.ItsG5ReplayEndpoint;
import rodas.linklayer.ieee80211.ItsG5Interface;
import inet.mobility.static.StationaryMobility;
import inet.networklayer.common.InterfaceTable;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;

module ItsG5LoadStation
{
    parameters:
        string osgModel = default("");
        string osgModelColor = default("");
        @networkNode;
        @display("bgb=500,260,#f4f7fa,#b8c5d0,1;i=automotive/realistic/vehicle;is=s");
    submodules:
        mobility: StationaryMobility {
            @display("p=410,70");
        }
        interfaceTable: InterfaceTable {
            @display("p=410,170");
        }
        endpoint: ItsG5ReplayEndpoint {
            radioModule = "^.wlan.radio";
            channelAccessModule = "^.wlan.mac.hcf";
            @display("p=90,70");
        }
        wlan: ItsG5Interface {
            interfaceTableModule = absPath("^.interfaceTable");
            radio.antenna.mobilityModule = "^.^.^.mobility";
            @display("p=260,170");
        }
    connections allowunconnected:
        endpoint.out --> wlan.upperLayerIn;
        endpoint.in <-- wlan.upperLayerOut;
}

network ItsG5Load
{
    parameters:
        @display("bgb=94,140,#f4f7fa,#b8c5d0,1");
        @figure[margin](type=rectangle; pos=-24,0; size=24,140; fillColor=#f4f7fa; lineOpacity=0);
        @figure[submodules];
    submodules:
        radioMedium: Ieee80211ScalarRadioMedium {
            @display("p=44,46;is=s");
        }
        sender: ItsG5LoadStation {
            @display("p=25,100;i=automotive/realistic/vehicle,#e53935,65");
        }
        receiver: ItsG5LoadStation {
            @display("p=80,100");
        }
}
