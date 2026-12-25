//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.wireless.itsg5.highway;

import rodas.applications.its.sumo.DenmHazardResponseApp;
import rodas.applications.its.sumo.IntersectionObservationApp;
import rodas.applications.its.sumo.SumoIntersectionStateProvider;
import inet.common.geometry.common.Wgs84AnchoredGeographicCoordinateSystem;
import rodas.environment.sumo.SumoPhysicalEnvironment;
import rodas.mobility.sumo.SumoScenarioManager;
import rodas.node.its.ItsStation;
import rodas.node.sumo.SumoNodeManager;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;
import rodas.showcases.wireless.itsg5.ItsG5LoadStation;
import rodas.visualizer.canvas.automotive.ItsPacketExchangeCanvasVisualizer;
import inet.visualizer.canvas.scene.SceneCanvasVisualizer;
import rodas.visualizer.canvas.sumo.SumoRoadNetworkCanvasVisualizer;
import rodas.visualizer.canvas.sumo.traffic.SumoTrafficCanvasVisualizer;
import rodas.visualizer.canvas.sumo.traffic.SumoTrafficLightCanvasVisualizer;
import inet.visualizer.osg.physicallayer.MediumOsgVisualizer;
import inet.visualizer.osg.physicallayer.TracingObstacleLossOsgVisualizer;
import inet.visualizer.osg.scene.NetworkNodeOsgVisualizer;
import rodas.visualizer.osg.sumo.SumoRoadNetworkOsgVisualizer;
import rodas.visualizer.osg.sumo.traffic.SumoTrafficLightOsgVisualizer;
import rodas.visualizer.osg.sumo.traffic.SumoTrafficOsgVisualizer;

//
// Connected vehicle on the SUMO highway corridor with closed-loop DENM braking
// and optional MAPEM/SPATEM ramp-meter signal observation.
//
module SumoHighwayVehicle extends ItsStation
{
    parameters:
        @display("bgb=720,590,#f4f7fa,#b8c5d0,1;i=automotive/realistic/vehicle;is=vs");
        string vehicleId;
        string sumoManagerModule;
        int utcOriginMilliseconds = default(3599500);
        bool hazardResponseEnabled = default(true);
        bool observeRampSignal = default(this.vehicleId == "ramp0" || this.vehicleId == "ramp1" || this.vehicleId == "ramp2");
        mobility.typename = "SumoMobility";
        mobility.vehicleId = this.vehicleId;
        mobility.sumoManagerModule = this.sumoManagerModule;
        mobility.initialX = default(0m);
        mobility.initialY = default(0m);
        mobility.maxSpeed = default(45mps);
        mobility.updateDisplayStringIconRotation = default(true);
        mapemEnabled = true;
        spatemEnabled = true;
        osgModel = default(
            this.vehicleId == "eb_platoon3" || this.vehicleId == "wb_patrol0" ? "3d/automotive/patrol.osgb.(-2.25,0,0).trans" :
            (index % 4 == 0 ? "3d/automotive/crimson.osgb.(-2.25,0,0).trans" :
            (index % 4 == 1 ? "3d/automotive/cobalt.osgb.(-2.25,0,0).trans" :
            (index % 4 == 2 ? "3d/automotive/pearl.osgb.(-2.25,0,0).trans" :
                              "3d/automotive/slate.osgb.(-2.25,0,0).trans"))));
    submodules:
        hazardResponse: DenmHazardResponseApp {
            respondToHazard = parent.hazardResponseEnabled;
            @display("p=250,395");
        }
        rampObserver: IntersectionObservationApp if observeRampSignal {
            sourceStationId = 101;
            ingressLane = 1;
            egressLane = 2;
            utcOriginMilliseconds = parent.utcOriginMilliseconds;
            @display("p=250,505");
        }
}

//
// 3D OSG + SUMO European motorway interchange showcasing ETSI ITS-G5 V2X,
// multi-hop rectangular GeoBroadcast DENMs, closed-loop SUMO speed adaptation,
// MAPEM/SPATEM ramp metering, dielectric obstacle loss, and DCC congestion control.
//
network ItsG5Highway
{
    parameters:
        bool includeExchangeVisualizer = default(false); // Preserve generated station IDs in existing runs
        @display("bgb=1160,765,#edf4f4");
        @figure[header](type=rectangle; pos=0,0; size=1160,59; fillColor=#17344a; lineOpacity=0);
        @figure[title](type=text; pos=22,16; text="ITS-G5   /   Motorway interchange"; font=Sans,15,bold; color=#ffffff);
        @figure[key](type=text; pos=577,22; text="Ring   Submission       Arrow   Accepted message       Lateral scale exaggerated"; font=Sans,10; color=#bce9e5);
        @figure[supportPanel](type=rectangle; pos=15,508; size=1130,235; cornerRadius=8; fillColor=#e2ebef; lineOpacity=0);
        @figure[submodules];
        bool backgroundLoadEnabled = default(false);
        int utcOriginMilliseconds = default(3599500);
    submodules:
        coordinateSystem: Wgs84AnchoredGeographicCoordinateSystem {
            sceneLatitude = 48.1351deg;
            sceneLongitude = 11.5820deg;
            sceneHeading = 90deg;
            sceneBank = 180deg;
            @display("p=115,535;is=vs");
        }
        physicalEnvironment: SumoPhysicalEnvironment { @display("p=338,535;is=vs"); }
        radioMedium: Ieee80211ScalarRadioMedium { @display("p=535,535;is=vs"); }
        sumoManager: SumoScenarioManager { @display("p=710,535;is=vs"); }
        nodeManager: SumoNodeManager {
            @display("p=880,535;is=vs");
            hostType = default("rodas.showcases.wireless.itsg5.highway.SumoHighwayVehicle");
        }
        rampRsu: ItsStation {
            @display("p=256,159;i=automotive/realistic/roadside;is=s");
            stationId = 101;
            roadsideUnit = true;
            mapemEnabled = true;
            spatemEnabled = true;
        }
        hazardRsu: ItsStation {
            @display("p=813,231;i=automotive/realistic/roadside;is=s");
            stationId = 102;
            roadsideUnit = true;
        }
        rampProvider: SumoIntersectionStateProvider {
            @display("p=1050,535;is=vs");
            mapemModule = "^.rampRsu.mapem";
            spatemModule = "^.rampRsu.spatem";
            utcOriginMilliseconds = parent.utcOriginMilliseconds;
        }
        backgroundLoad: ItsG5LoadStation if backgroundLoadEnabled {
            @display("p=430,185");
        }
        sceneVisualizer: SceneCanvasVisualizer { @display("p=110,610;is=vs"); }
        exchangeVisualizer: ItsPacketExchangeCanvasVisualizer if includeExchangeVisualizer {
            displayIntersectionMessages = true;
            panelPosition = "185 410";
            fadeOutTime = default(200ms);
            @display("p=1020,400;is=vs");
        }
        roadVisualizer: SumoRoadNetworkCanvasVisualizer {
            displayRoadSurfaces = default(true);
            @display("p=315,610;is=vs");
        }
        trafficVisualizer: SumoTrafficCanvasVisualizer {
            vehicleIcon = default("automotive/realistic/vehicle_s");
            @display("p=520,610;is=vs");
        }
        lightVisualizer: SumoTrafficLightCanvasVisualizer { @display("p=725,610;is=vs"); }
        roadOsgVisualizer: SumoRoadNetworkOsgVisualizer { @display("p=115,685;is=vs"); }
        trafficOsgVisualizer: SumoTrafficOsgVisualizer { @display("p=335,685;is=vs"); }
        lightOsgVisualizer: SumoTrafficLightOsgVisualizer { @display("p=555,685;is=vs"); }
        networkNodeVisualizer: NetworkNodeOsgVisualizer { @display("p=990,610;is=vs"); }
        mediumOsgVisualizer: MediumOsgVisualizer { @display("p=785,685;is=vs"); }
        obstacleLossVisualizer: TracingObstacleLossOsgVisualizer { @display("p=1035,685;is=vs"); }
}
