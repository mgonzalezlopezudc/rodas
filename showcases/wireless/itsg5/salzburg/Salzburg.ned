//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.wireless.itsg5.salzburg;

import inet.common.geometry.common.Wgs84AnchoredGeographicCoordinateSystem;
import inet.mobility.single.BonnMotionMobility;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;
import inet.visualizer.canvas.scene.SceneCanvasVisualizer;
import rodas.applications.its.sumo.CrossingRiskDetector;
import rodas.applications.its.sumo.DenmHazardResponseApp;
import rodas.applications.its.VamService;
import rodas.applications.its.CpmService;
import rodas.applications.its.sumo.VamCrossingDetector;
import rodas.examples.automotive.gateway.GatewayScenario;
import rodas.mobility.sumo.SumoMobility;
import rodas.mobility.sumo.SumoScenarioManager;
import rodas.node.its.ItsStation;
import rodas.showcases.wireless.itsg5.sumo.SumoItsVehicle;
import rodas.visualizer.canvas.common.PacketExchangeCanvasVisualizer;
import rodas.visualizer.canvas.sumo.SumoRoadNetworkCanvasVisualizer;

module RecordedUser
{
    parameters:
        int track;
        @statistic[east](source=xCoord(mobilityPos(mobilityStateChanged)); record=vector; unit=m);
        @statistic[north](source=yCoord(mobilityPos(mobilityStateChanged)); record=vector; unit=m);
    submodules:
        mobility: BonnMotionMobility {
            nodeId = parent.track;
            traceFile = "recorded.movements";
            updateInterval = 0s;
        }
}

module ThroughRider
{
    submodules:
        mobility: SumoMobility {
            sumoManagerModule = "^.^.sumoManager";
            vehicleId = "rider";
            maxSpeed = 10mps;
            // SUMO front position and yaw before the first live sample.
            initialX = -16.97711m;
            initialY = 5.84269m;
            initialHeading = -16.81837deg;
        }
}

module CpmRoadside extends ItsStation
{
    parameters:
        bool cpmEnabled = default(false);
        btp.localPorts = this.cpmEnabled ? [2001, 2002, 2009] : [2001, 2002];
    submodules:
        cpm: CpmService if cpmEnabled {
            stationId = parent.stationId;
            managerModule = "^.^.sumoManager";
        }
    connections:
        cpm.lowerLayerOut --> btp.upperLayerIn++ if cpmEnabled;
        cpm.lowerLayerIn <-- btp.upperLayerOut++ if cpmEnabled;
}

module VamVehicle extends SumoItsVehicle
{
    parameters:
        bool cpmEnabled = default(false);
        bool vamEnabled = default(true);
        mapemEnabled = false;
        spatemEnabled = false;
        btp.localPorts = this.cpmEnabled ? (this.vamEnabled ? [2001, 2002, 2018, 2009] : [2001, 2002, 2009]) : (this.vamEnabled ? [2001, 2002, 2018] : [2001, 2002]);
        @display("bgb=850,660");
    submodules:
        vam: VamService if vamEnabled {
            stationId = parent.stationId;
            stationType = parent.stationType;
            @display("p=75,585");
        }
        cpm: CpmService if cpmEnabled {
            stationId = parent.stationId;
        }
    connections:
        vam.lowerLayerOut --> btp.upperLayerIn++ if vamEnabled;
        vam.lowerLayerIn <-- btp.upperLayerOut++ if vamEnabled;
        cpm.lowerLayerOut --> btp.upperLayerIn++ if cpmEnabled;
        cpm.lowerLayerIn <-- btp.upperLayerOut++ if cpmEnabled;
}

module TurningCar extends VamVehicle
{
    parameters:
        vehicleId = "car";
        sumoManagerModule = "^.^.sumoManager";
        mobility.initialX = -11.30661m;
        mobility.initialY = 6.65399m;
        mobility.initialHeading = -14.44885deg;
    submodules:
        risk: VamCrossingDetector if vamEnabled || cpmEnabled {
            useCpm = parent.cpmEnabled;
            vamModule = parent.cpmEnabled ? "^.cpm" : "^.vam";
            @display("p=315,585");
        }
        response: DenmHazardResponseApp {
            warningSpeed = 0mps;
            respondToHazard = default(false);
            @display("p=610,585");
        }
}

network Salzburg
{
    parameters:
        bool recorded = default(false);
        bool onboardNetwork = default(false);
        bool d2d = default(false);
        bool matchedSensor = default(false);
        bool collective = default(false);
        bool infrastructure = default(true);
        int backgroundStations = default(0);
        @display("bgb=1030,756,#f2f6f7");
        @figure[header](type=rectangle; pos=0,0; size=1030,68; fillColor=#16344a; lineOpacity=0);
        @figure[title](type=text; pos=20,10; text="BOTH HAD GREEN   /   Salzburg"; color=#ffffff; font=Sans,15,bold);
        @figure[caption](type=text; pos=20,40; text=""; color=#d4f1ef; font=Sans,10);
        @figure[light](type=oval; pos=786,24; size=18,18; fillColor=#44dca0; lineOpacity=0);
        @figure[group](type=text; pos=813,24; text="30:63:1    Shared green"; color=#ffffff; font=Sans,10);
        @figure[crossing](type=oval; pos=400,301; size=28,28; fillColor=#ffcf64; fillOpacity=0.6; lineColor=#d86511);
        @figure[submodules];
    submodules:
        scene: SceneCanvasVisualizer {
            viewAngle = "x right y up z out";
            viewScale = "17 17";
            viewTranslation = "414 315";
            descriptionFigure = "caption";
            animationSpeed = 0.4;
            @display("p=64,680;is=s");
        }
        paths: SumoRoadNetworkCanvasVisualizer {
            roadNetwork = xmldoc("paths.net.xml");
            displayRoadSurfaces = true;
            @display("p=177,680;is=s");
        }
        // The NED reference shows all alternatives at once. At run time
        // the mobility modules place the active pair on the road.
        recordedCar: RecordedUser if recorded {
            track = 0;
            @display("p=125,155;i=automotive/realistic/vehicle;is=s");
        }
        recordedRider: RecordedUser if recorded {
            track = 1;
            @display("p=125,285;b=23,12,oval,#ee8725,#974014");
        }
        coordinateSystem: Wgs84AnchoredGeographicCoordinateSystem if !recorded {
            sceneBank = 180deg;
            @display("p=720,680;is=s");
        }
        radioMedium: Ieee80211ScalarRadioMedium if !recorded {
            @display("p=923,680;is=s");
        }
        sumoManager: SumoScenarioManager if !recorded {
            @display("p=920,147;is=s");
        }
        detector: CrossingRiskDetector if !recorded {
            monitorOnly = !parent.infrastructure || parent.collective;
            latitude = parent.coordinateSystem.sceneLatitude;
            longitude = parent.coordinateSystem.sceneLongitude;
            turningVehicle = "car";
            throughVehicle = "rider";
            turningLane = "car_0";
            throughLane = "rider_0";
            @display("p=725,147;is=s");
        }
        roadside: CpmRoadside if !recorded && infrastructure {
            cpmEnabled = parent.collective || parent.matchedSensor;
            mobility.initFromDisplayString = false;
            mobility.initialX = -2m;
            mobility.initialY = 9m;
            mobility.initialZ = 0m;
            stationId = 100;
            roadsideUnit = true;
            @display("p=520,147;i=automotive/realistic/roadside;is=s");
        }
        car: TurningCar if !recorded {
            stationId = 10;
            vamEnabled = parent.d2d;
            cpmEnabled = parent.collective;
            risk.riderId = 20;
            risk.turningLane = parent.detector.turningLane;
            risk.turningCrossing = parent.detector.turningCrossing;
            risk.horizon = parent.detector.horizon;
            risk.maxSeparation = parent.detector.maxSeparation;
            @display("p=315,155;i=automotive/realistic/vehicle;is=s");
        }
        rider: ThroughRider if !recorded && !d2d {
            @display("p=315,285;b=23,12,oval,#ee8725,#974014");
        }
        connectedRider: VamVehicle if !recorded && d2d {
            stationId = 20;
            stationType = 2;
            vehicleId = "rider";
            sumoManagerModule = "^.^.sumoManager";
            mobility.initialX = -16.97711m;
            mobility.initialY = 5.84269m;
            mobility.initialHeading = -16.81837deg;
            mobility.maxSpeed = 10mps;
            vam.generationEnabled = true;
            @display("p=315,405;b=23,12,oval,#ee8725,#974014;i=-;is=s");
        }
        background[backgroundStations]: ItsStation {
            mobility.initFromDisplayString = false;
            stationId = 200 + index;
            mobility.initialX = -12m + 3m * index;
            mobility.initialY = 13m;
            mobility.initialZ = 0m;
            @display("p=635,405;i=automotive/realistic/roadside;is=vs");
        }
        riderExchange: PacketExchangeCanvasVisualizer if !recorded && d2d {
            displayExchanges = true;
            displayCounters = true;
            displayDelays = true;
            serviceName = "VAM";
            startSignal = "reportSubmitted";
            endSignal = "reportReceived";
            lineColor = "#b85103";
            panelPosition = "30 420";
            panelIndex = parent.infrastructure ? 1 : 0;
            @display("p=480,680;is=s");
        }
        exchange: PacketExchangeCanvasVisualizer if !recorded && infrastructure {
            displayExchanges = true;
            displayCounters = true;
            displayDelays = true;
            serviceName = "DENM";
            startSignal = "denmSubmitted";
            endSignal = "denmReceived";
            fadeOutTime = 1s;
            panelPosition = "30 420";
            @display("p=301,680;is=s");
        }
        onboard: GatewayScenario if onboardNetwork && !recorded {
            @display("p=830,255;i=automotive/realistic/gateway");
        }
}
