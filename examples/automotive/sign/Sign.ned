// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.sign;
import rodas.examples.automotive.ivim.RoadworkStation;
import rodas.applications.its.sumo.PhysicalRoadSign;
import inet.common.geometry.common.Wgs84AnchoredGeographicCoordinateSystem;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;
import rodas.mobility.sumo.SumoScenarioManager;
module SignVehicle extends RoadworkStation {
    submodules: physical: PhysicalRoadSign;
}
network SignComparison {
    submodules:
        coordinateSystem: Wgs84AnchoredGeographicCoordinateSystem { sceneLatitude=0deg; sceneLongitude=0deg; sceneHeading=90deg; sceneBank=180deg; }
        radioMedium: Ieee80211ScalarRadioMedium;
        sumoManager: SumoScenarioManager;
        sign: RoadworkStation { publisher=true; roadsideUnit=true; stationId=100; }
        east: SignVehicle { vehicleId="east"; mobility.vehicleId="east"; mobility.sumoManagerModule="^.^.sumoManager"; }
        west: RoadworkStation { vehicleId="west"; mobility.vehicleId="west"; mobility.sumoManagerModule="^.^.sumoManager"; }
}
