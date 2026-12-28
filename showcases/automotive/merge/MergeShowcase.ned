// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.showcases.automotive.merge;

import inet.common.geometry.common.Wgs84AnchoredGeographicCoordinateSystem;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;
import inet.visualizer.canvas.scene.SceneCanvasVisualizer;
import rodas.examples.automotive.merge.MergeVehicle;
import rodas.mobility.sumo.SumoScenarioManager;
import rodas.visualizer.canvas.common.PacketExchangeCanvasVisualizer;

// Record front-bumper coordinates directly, including travel after crossing.
module TrackedMergeVehicle extends MergeVehicle
{
    parameters:
        @statistic[coordX](source="xCoord(mobilityPos(mobilityStateChanged))"; record=vector; unit=m);
        @statistic[coordY](source="yCoord(mobilityPos(mobilityStateChanged))"; record=vector; unit=m);
}

// Both stations broadcast. Show just the reports the mainline car can use.
network MergeShowcase
{
    parameters:
        @display("bgb=920,480,#edf4f4");
        @figure[banner](type=rectangle; pos=0,0; size=920,58; fillColor=#193950; lineOpacity=0);
        @figure[title](type=text; pos=22,16; text="Who goes first?"; font=Sans,15,bold; color=#ffffff);
        @figure[legend](type=text; pos=350,21; text="Ramp to mainline   /   Decoded position reports       Lateral scale exaggerated"; font=Sans,10; color=#bce9e5);
        @figure[verge](type=rectangle; pos=0,110; size=920,80; fillColor=#cfe2d2; lineOpacity=0);
        @figure[rampLane](type=polyline; points=28,329,365,170,391,157,416,151; lineWidth=48; lineColor=#a1b5c2; zoomLineWidth=true);
        @figure[throughLane](type=rectangle; pos=28,125; size=864,50; fillColor=#a1b5c2; lineOpacity=0);
        @figure[edge](type=line; points=28,128,892,128; lineWidth=2; lineColor=#ffffff);
        @figure[finish](type=line; points=416,108,416,203; lineWidth=3; lineColor=#bd5628; lineStyle=dashed);
        @figure[point](type=text; pos=416,90; anchor=c; text="Shared lane begins at 161.8 m"; font=Sans,11,bold; color=#904120);
        @figure[submodules];
    submodules:
        coordinateSystem: Wgs84AnchoredGeographicCoordinateSystem {
            sceneLatitude = 0deg;
            sceneLongitude = 0deg;
            sceneHeading = 90deg;
            sceneBank = 180deg;
            @display("p=310,414;is=s");
        }
        radioMedium: Ieee80211ScalarRadioMedium { @display("p=455,414;is=s"); }
        sumoManager: SumoScenarioManager { @display("p=585,414;is=s"); }
        main: TrackedMergeVehicle {
            stationId = 10;
            vehicleId = "main";
            @display("p=180,150;i=automotive/realistic/vehicle,#087caa,55;is=s");
        }
        ramp: TrackedMergeVehicle {
            stationId = 11;
            vehicleId = "ramp";
            @display("p=148,273;i=automotive/realistic/vehicle,#f09010,70;is=s");
        }
        scene: SceneCanvasVisualizer {
            viewScale = "2.4 -6";
            viewTranslation = "28 320.4";
            animationSpeed = default(0.65);
            @display("p=705,414;is=s");
        }
        reports: PacketExchangeCanvasVisualizer {
            displayExchanges = true;
            displayCounters = true;
            panelPosition = "24 378";
            senderFilter = "ramp";
            receiverFilter = "main";
            moduleFilter = "**.cam";
            serviceName = "Ramp CAM";
            startSignal = "camGenerated";
            endSignal = "camReceived";
            @display("p=825,414;is=s");
        }
}
