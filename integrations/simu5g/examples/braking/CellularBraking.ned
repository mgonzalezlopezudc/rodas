// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.cellularexamples.braking;

import inet.common.scenario.ScenarioManager;
import inet.common.geometry.common.Wgs84AnchoredGeographicCoordinateSystem;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;
import rodas.examples.automotive.connected.BrakeVehicle;
import rodas.examples.automotive.gateway.GatewayScenario;
import rodas.cellular.Mode2Pool;
import rodas.cellular.WarningUpdates;
import rodas.mobility.sumo.SumoScenarioManager;
import inet.node.ethernet.Eth10G;
import simu5g.nodes.MecHost;
import simu5g.simulations.nr.networks.MultiCell_Standalone;

// The two inherited UEs follow the lead and rear stations through AttachedMobility.
// Only the stations interact with the traffic simulator.
network CellularBraking extends MultiCell_Standalone
{
    parameters:
        bool hasPoolScenario = default(false);
        bool usePc5 = default(false);
        bool updateStream = default(false);
        bool useMec = default(false);
    submodules:
        stream: WarningUpdates if updateStream {
            @display("p=950,360");
        }
        poolScenario: ScenarioManager if usePc5 && hasPoolScenario;
        pool: Mode2Pool if usePc5 {
            @display("p=950,300");
        }
        mecHost: MecHost if useMec {
            @display("p=850,210");
        }
        coordinateSystem: Wgs84AnchoredGeographicCoordinateSystem {
            sceneLatitude = 0deg;
            sceneLongitude = 0deg;
            sceneHeading = 90deg;
            sceneBank = 180deg;
            @display("p=60,480");
        }
        itsMedium: Ieee80211ScalarRadioMedium {
            @display("p=60,550");
        }
        sumoManager: SumoScenarioManager {
            @display("p=60,620");
        }
        front: BrakeVehicle {
            stationId = 10;
            vehicleId = "front";
            brakeSource = true;
            @display("p=710,550");
        }
        middle: BrakeVehicle {
            stationId = 11;
            vehicleId = "middle";
            @display("p=510,550");
        }
        rear: BrakeVehicle {
            stationId = 12;
            vehicleId = "rear";
            @display("p=310,550");
        }
        onboard: GatewayScenario {
            @display("p=900,550");
        }
    connections:
        mecHost.ppp++ <--> Eth10G <--> iUpf.pppg++ if useMec;
}
