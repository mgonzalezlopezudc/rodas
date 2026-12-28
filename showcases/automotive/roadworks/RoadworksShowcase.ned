// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.showcases.automotive.roadworks;

import inet.common.geometry.common.Wgs84AnchoredGeographicCoordinateSystem;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;
import inet.visualizer.canvas.scene.SceneCanvasVisualizer;
import rodas.examples.automotive.ivim.RoadworkStation;
import rodas.examples.automotive.sign.SignVehicle;
import rodas.mobility.sumo.SumoScenarioManager;
import rodas.visualizer.canvas.common.PacketExchangeCanvasVisualizer;

module TrackedSignVehicle extends SignVehicle
{
    parameters:
        @statistic[coordX](source="xCoord(mobilityPos(mobilityStateChanged))"; record=vector; unit=m);
}

// Show the radio station separately from the point of sign recognition.
network RoadworksShowcase
{
    parameters:
        @display("bgb=920,448,#edf4f4");
        @figure[banner](type=rectangle; pos=0,0; size=920,58; fillColor=#193950; lineOpacity=0);
        @figure[title](type=text; pos=22,16; text="Five metres to slow down"; font=Sans,15,bold; color=#ffffff);
        @figure[legend](type=text; pos=475,21; text="Radio station at 100 m      /      Lateral scale exaggerated"; font=Sans,10; color=#bce9e5);
        @figure[verge](type=rectangle; pos=0,88; size=920,214; fillColor=#d5e5dd; lineOpacity=0);
        @figure[westbound](type=rectangle; pos=0,106; size=920,62; fillColor=#acbeca; lineOpacity=0);
        @figure[eastbound](type=rectangle; pos=0,218; size=920,62; fillColor=#acbeca; lineOpacity=0);
        @figure[zone](type=rectangle; pos=200,218; size=460,62; fillColor=#f7c589; lineOpacity=0);
        @figure[recognition](type=line; points=180,208,180,302; lineColor=#0e6079; lineWidth=3);
        @figure[entry](type=line; points=200,208,200,302; lineColor=#bd5628; lineWidth=3);
        @figure[first](type=text; pos=176,313; anchor=e; text="Sign seen at 30 m"; font=Sans,10,bold; color=#0e6079);
        @figure[second](type=text; pos=204,313; anchor=w; text="Entry at 35 m"; font=Sans,10,bold; color=#904120);
        @figure[submodules];
    submodules:
        coordinateSystem: Wgs84AnchoredGeographicCoordinateSystem {
            sceneLatitude = 0deg;
            sceneLongitude = 0deg;
            sceneHeading = 90deg;
            sceneBank = 180deg;
            @display("p=310,381;is=s");
        }
        radioMedium: Ieee80211ScalarRadioMedium { @display("p=455,381;is=s"); }
        sumoManager: SumoScenarioManager { @display("p=585,381;is=s"); }
        sign: RoadworkStation {
            publisher = true;
            roadsideUnit = true;
            stationId = 100;
            @display("p=460,193;i=automotive/realistic/roadside;is=s");
        }
        east: TrackedSignVehicle {
            vehicleId = "east";
            mobility.vehicleId = "east";
            mobility.sumoManagerModule = "^.^.sumoManager";
            @display("p=100,249;i=automotive/realistic/vehicle,#06759c,55;is=s");
        }
        west: RoadworkStation {
            vehicleId = "west";
            mobility.vehicleId = "west";
            mobility.sumoManagerModule = "^.^.sumoManager";
            @display("p=820,137;i=automotive/realistic/vehicle;is=s");
        }
        scene: SceneCanvasVisualizer {
            viewScale = "4 -35";
            viewTranslation = "60 193";
            animationSpeed = default(0.4);
            @display("p=705,381;is=s");
        }
        frames: PacketExchangeCanvasVisualizer {
            displayExchanges = true;
            displayCounters = true;
            panelPosition = "24 346";
            senderFilter = "sign";
            receiverFilter = "east";
            moduleFilter = "**.wlan.mac";
            startSignal = "packetSentToLower";
            endSignal = "packetReceivedFromLower";
            serviceName = "Eastbound MAC";
            fadeOutTime = 1s;
            @display("p=825,381;is=s");
        }
}
