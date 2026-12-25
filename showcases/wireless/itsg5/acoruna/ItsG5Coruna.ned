//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.wireless.itsg5.acoruna;

import inet.common.geometry.common.Wgs84AnchoredGeographicCoordinateSystem;
import inet.environment.common.PhysicalEnvironment;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;
import inet.visualizer.canvas.environment.PhysicalEnvironmentCanvasVisualizer;
import inet.visualizer.canvas.scene.SceneCanvasVisualizer;
import rodas.mobility.sumo.SumoScenarioManager;
import rodas.node.its.ItsStation;
import rodas.node.sumo.SumoNodeManager;
import rodas.showcases.wireless.itsg5.sumo.SumoItsVehicle;
import rodas.visualizer.canvas.common.PacketExchangeCanvasVisualizer;
import rodas.visualizer.canvas.sumo.SumoRoadNetworkCanvasVisualizer;

// Record the SUMO positions used by the radio, including positions between CAMs.
module CorunaCar extends SumoItsVehicle
{
    parameters:
        @statistic[east](source=xCoord(mobilityPos(mobilityStateChanged)); record=vector; unit=m);
        @statistic[north](source=yCoord(mobilityPos(mobilityStateChanged)); record=vector; unit=m);
}

// A car crosses Praza de Pontevedra. Each receiver counts the same broadcasts
// independently. The bus stops are geographic landmarks for hypothetical radios.
network ItsG5Coruna
{
    parameters:
        @display("bgb=1030,760,#f4f6f5");
        @figure[header](type=rectangle; pos=0,0; size=1030,104; fillColor=#18364a; lineOpacity=0);
        @figure[title](type=text; pos=28,17; text="A Coruña   /   Praza de Pontevedra"; font=Sans,18,bold; color=#ffffff);
        @figure[subtitle](type=text; pos=30,56; text="Arrows mark position reports accepted at each stop"; font=Sans,11; color=#bbdcd9);
        @figure[square](type=text; pos=317,201; text="Praza de Pontevedra"; font=Sans,12,bold; color=#526479);
        @figure[rubine](type=text; pos=43,215; text="Av. de Rubine"; font=Sans,10,bold; color=#34536a);
        @figure[vega](type=text; pos=742,549; text="Juana de Vega"; font=Sans,10,bold; color=#34536a);
        @figure[credit](type=text; pos=24,639; text="Map data © OpenStreetMap contributors   ·   www.openstreetmap.org/copyright   ·   Stop locations from Concello da Coruña / Cía. de Tranvías"; font=Sans,9; color=#435f6e);
        @figure[tools](type=rectangle; pos=0,666; size=1030,94; fillColor=#e3ebef; lineOpacity=0);
        @figure[submodules];
        camLinks[*].displayExchanges = true;
        camLinks[*].displayCounters = true;
        camLinks[*].startSignal = "camGenerated";
        camLinks[*].endSignal = "camReceived";
        camLinks[*].panelPosition = "610 12";
        camLinks[*].fadeOutTime = 600ms;
    submodules:
        coordinateSystem: Wgs84AnchoredGeographicCoordinateSystem {
            // SUMO's Y axis points north. Both simulators use the same local origin.
            sceneLatitude = 43.367657deg;
            sceneLongitude = -8.406388deg;
            sceneBank = 180deg;
            @display("p=68,690;is=vs");
        }
        radioMedium: Ieee80211ScalarRadioMedium { @display("p=192,690;is=vs"); }
        sumoManager: SumoScenarioManager { @display("p=303,690;is=vs"); }
        nodeManager: SumoNodeManager {
            hostType = "rodas.showcases.wireless.itsg5.acoruna.CorunaCar";
            @display("p=414,690;is=vs");
        }
        physicalEnvironment: PhysicalEnvironment { @display("p=548,690;is=vs"); }
        scene: SceneCanvasVisualizer { @display("p=663,690;is=vs"); }
        roads: SumoRoadNetworkCanvasVisualizer { @display("p=730,690;is=vs"); }
        buildings: PhysicalEnvironmentCanvasVisualizer { @display("p=810,690;is=vs"); }
        camLinks[2]: PacketExchangeCanvasVisualizer {
            receiverFilter = index == 0 ? "stop186" : "stop526";
            serviceName = index == 0 ? "186   Pontevedra" : "526   Juana de Vega";
            lineColor = index == 0 ? "#00766e" : "#b84416";
            bend = index == 0 ? 0.13 : -0.13;
            panelIndex = index;
            @display("p=900,690,row,84;is=vs");
        }
        stop186: ItsStation {
            roadsideUnit = true;
            stationId = 186;
            @display("p=552,270;i=automotive/realistic/roadside;is=s");
        }
        stop526: ItsStation {
            roadsideUnit = true;
            stationId = 526;
            @display("p=720,313;i=automotive/realistic/roadside;is=s");
        }
}
