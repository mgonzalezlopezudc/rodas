//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.examples.automotive.merge;

import rodas.applications.its.sumo.CooperativeMergeApp;
import inet.common.geometry.common.Wgs84AnchoredGeographicCoordinateSystem;
import rodas.mobility.sumo.SumoScenarioManager;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;
import rodas.showcases.wireless.itsg5.sumo.SumoItsVehicle;

module MergeVehicle extends SumoItsVehicle
{
    parameters:
        @display("i=automotive/realistic/vehicle");
        sumoManagerModule = "^.^.sumoManager";
    submodules:
        advice: CooperativeMergeApp {
            @display("p=250,395");
        }
}

network CooperativeMerge
{
    parameters:
        @display("bgb=600,275,#f4f7fa,#b8c5d0,1");
    submodules:
        coordinateSystem: Wgs84AnchoredGeographicCoordinateSystem {
            sceneLatitude = 0deg;
            sceneLongitude = 0deg;
            sceneHeading = 90deg;
            sceneBank = 180deg;
            @display("p=110,65");
        }
        radioMedium: Ieee80211ScalarRadioMedium {
            @display("p=300,65");
        }
        sumoManager: SumoScenarioManager {
            @display("p=490,65");
        }
        main: MergeVehicle {
            stationId = 10;
            vehicleId = "main";
            @display("p=395,185");
        }
        ramp: MergeVehicle {
            stationId = 11;
            vehicleId = "ramp";
            @display("p=205,185");
        }
}
