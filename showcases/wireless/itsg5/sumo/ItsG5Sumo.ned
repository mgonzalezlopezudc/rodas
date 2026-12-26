//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.wireless.itsg5.sumo;

import inet.common.geometry.common.Wgs84AnchoredGeographicCoordinateSystem;
import rodas.mobility.sumo.SumoScenarioManager;
import rodas.node.its.ItsStation;
import rodas.node.sumo.SumoNodeManager;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;
import rodas.visualizer.canvas.automotive.ItsPacketExchangeCanvasVisualizer;
import inet.visualizer.canvas.scene.SceneCanvasVisualizer;
import rodas.visualizer.canvas.sumo.SumoRoadNetworkCanvasVisualizer;

module SumoItsVehicle extends ItsStation
{
    parameters:
        string vehicleId;
        string sumoManagerModule;
        mobility.typename = "SumoMobility";
        mobility.vehicleId = this.vehicleId;
        mobility.sumoManagerModule = this.sumoManagerModule;
        mobility.initialX = default(0m);
        mobility.initialY = default(0m);
        mobility.maxSpeed = default(20mps);
        mobility.updateDisplayStringIconRotation = default(true);
        @display("i=automotive/realistic/vehicle;is=s");
}

network ItsG5Sumo
{
    parameters:
        bool includeExchangeVisualizer = default(false); // Preserve generated station IDs in existing runs
        @display("bgb=830,480,#edf4f4");
        @figure[header](type=rectangle; pos=0,0; size=830,59; fillColor=#17344a; lineOpacity=0);
        @figure[title](type=text; pos=22,16; text="ITS-G5   /   SUMO traffic"; font=Sans,15,bold; color=#ffffff);
        @figure[key](type=text; pos=481,22; text="Ring   Submission       Arrow   Accepted message"; font=Sans,10; color=#bce9e5);
        @figure[supportPanel](type=rectangle; pos=15,72; size=800,140; cornerRadius=8; fillColor=#e2ebef; lineOpacity=0);
        @figure[submodules];
    submodules:
        coordinateSystem: Wgs84AnchoredGeographicCoordinateSystem {
            sceneLatitude = 0deg;
            sceneLongitude = 0deg;
            sceneHeading = 90deg;
            sceneBank = 180deg;
            @display("p=115,96;is=vs");
        }
        radioMedium: Ieee80211ScalarRadioMedium { @display("p=315,96;is=vs"); }
        sumoManager: SumoScenarioManager { @display("p=515,96;is=vs"); }
        nodeManager: SumoNodeManager {
            hostType = default("rodas.showcases.wireless.itsg5.sumo.SumoItsVehicle");
            @display("p=715,96;is=vs");
        }
        roadside: CorridorRoadside {
            stationId = 100;
            roadsideUnit = true;
            @display("p=415,300;i=automotive/realistic/roadside;is=s");
        }
        sceneVisualizer: SceneCanvasVisualizer {
            animationSpeed = default(0.25);
            @display("p=210,170;is=vs");
        }
        exchangeVisualizer: ItsPacketExchangeCanvasVisualizer if includeExchangeVisualizer {
            panelPosition = default("220 380");
            @display("p=415,170;is=vs");
        }
        roadVisualizer: SumoRoadNetworkCanvasVisualizer {
            displayRoadSurfaces = default(true);
            @display("p=620,170;is=vs");
        }
}
