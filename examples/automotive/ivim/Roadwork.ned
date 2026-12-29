// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.ivim;
import inet.common.geometry.common.Wgs84AnchoredGeographicCoordinateSystem;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;
import rodas.applications.its.RoadworkAdvice;
import rodas.applications.its.sumo.EmergencyBrakeApp;
import rodas.mobility.sumo.SumoScenarioManager;
import rodas.node.its.ItsStation;

module RoadworkStation extends ItsStation
{
    parameters:
        bool publisher = default(false);
        bool brakeEnabled = default(false);
        string vehicleId = default("");
        bool standardIvim = default(false);
        int advicePort = default(standardIvim ? 2006 : 60003);
        btp.localPorts = [2001, 2002, advicePort];
        mobility.typename = publisher ? "StationaryMobility" : "SumoMobility";
    submodules:
        advice: RoadworkAdvice {
            publisher = parent.publisher;
            standardIvim = parent.standardIvim;
            port = parent.advicePort;
        }
        brake: EmergencyBrakeApp if brakeEnabled {
            broadcast = false;
        }
    connections:
        advice.lowerLayerOut --> btp.upperLayerIn++;
        advice.lowerLayerIn <-- btp.upperLayerOut++;
}

network Roadwork
{
    submodules:
        coordinateSystem: Wgs84AnchoredGeographicCoordinateSystem {
            sceneLatitude = 0deg; sceneLongitude = 0deg; sceneHeading = 90deg; sceneBank = 180deg;
        }
        radioMedium: Ieee80211ScalarRadioMedium;
        sumoManager: SumoScenarioManager;
        sign: RoadworkStation { publisher = true; roadsideUnit = true; stationId = 100; }
        east: RoadworkStation { vehicleId = "east"; mobility.vehicleId = "east"; mobility.sumoManagerModule = "^.^.sumoManager"; }
        west: RoadworkStation { vehicleId = "west"; mobility.vehicleId = "west"; mobility.sumoManagerModule = "^.^.sumoManager"; }
}
