// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.perception;
import inet.common.geometry.common.Wgs84AnchoredGeographicCoordinateSystem;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;
import rodas.applications.its.ICrossingPerception;
import rodas.mobility.sumo.SumoScenarioManager;
import rodas.node.its.ItsStation;

module PedestrianStation extends ItsStation
{
    parameters:
        bool vehicle = default(false);
        string vehicleId = default("");
        bool useCpm = default(false);
        btp.localPorts = [2001, 2002, useCpm ? 2009 : 60004];
        mobility.typename = vehicle ? "SumoMobility" : "StationaryMobility";
    submodules:
        perception: <default("PedestrianExperiment")> like ICrossingPerception { stationId = parent.stationId; useCpm = parent.useCpm; }
    connections:
        perception.lowerLayerOut --> btp.upperLayerIn++;
        perception.lowerLayerIn <-- btp.upperLayerOut++;
}

network PedestrianCrossing
{
    submodules:
        coordinateSystem: Wgs84AnchoredGeographicCoordinateSystem {
            sceneLatitude = 0deg; sceneLongitude = 0deg; sceneHeading = 90deg; sceneBank = 180deg;
        }
        radioMedium: Ieee80211ScalarRadioMedium;
        sumoManager: SumoScenarioManager;
        roadside: PedestrianStation { roadsideUnit = true; stationId = 100; }
        observer: PedestrianStation { vehicle = true; stationId = 101; mobility.vehicleId = "observer"; mobility.sumoManagerModule = "^.^.sumoManager"; }
        car: PedestrianStation { vehicle = true; stationId = 102; mobility.vehicleId = "car"; mobility.sumoManagerModule = "^.^.sumoManager"; }
}
