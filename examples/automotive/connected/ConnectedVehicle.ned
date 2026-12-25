//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.examples.automotive.connected;

import rodas.applications.its.sumo.DenmHazardResponseApp;
import rodas.applications.its.sumo.CooperativeCruiseControl;
import rodas.applications.its.sumo.EmergencyBrakeApp;
import inet.common.geometry.common.Wgs84AnchoredGeographicCoordinateSystem;
import inet.common.scenario.ScenarioManager;
import rodas.examples.automotive.gateway.GatewayScenario;
import rodas.mobility.sumo.SumoScenarioManager;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;
import rodas.showcases.wireless.itsg5.sumo.SumoItsVehicle;

module BrakeVehicle extends SumoItsVehicle
{
    parameters:
        @display("bgb=720,590,#f4f7fa,#b8c5d0,1;i=automotive/realistic/vehicle");
        bool brakeSource = default(false);
        bool directResponse = default(false);
        int predecessorId = default(-1);
        sumoManagerModule = "^.^.sumoManager";
    submodules:
        brake: EmergencyBrakeApp if brakeSource {
            @display("p=250,395");
        }
        cruise: CooperativeCruiseControl if predecessorId >= 0 {
            predecessorId = parent.predecessorId;
            @display("p=250,505");
        }
        response: DenmHazardResponseApp {
            respondToHazard = parent.directResponse;
            warningSpeed = 0mps;
            @display("p=450,505");
        }
}

network ConnectedVehicle
{
    parameters:
        bool detailed = default(false);
        bool interruptActuator = default(false);
        @display("bgb=830,330,#f4f7fa,#b8c5d0,1");
    submodules:
        coordinateSystem: Wgs84AnchoredGeographicCoordinateSystem {
            sceneLatitude = 0deg;
            sceneLongitude = 0deg;
            sceneHeading = 90deg;
            sceneBank = 180deg;
            @display("p=105,245;is=s");
        }
        radioMedium: Ieee80211ScalarRadioMedium {
            @display("p=280,245;is=s");
        }
        sumoManager: SumoScenarioManager {
            @display("p=440,245;is=s");
        }
        front: BrakeVehicle {
            stationId = 10;
            vehicleId = "front";
            brakeSource = true;
            @display("p=610,140");
        }
        middle: BrakeVehicle {
            stationId = 11;
            vehicleId = "middle";
            @display("p=390,140");
        }
        rear: BrakeVehicle {
            stationId = 12;
            vehicleId = "rear";
            @display("p=165,140");
        }
        onboard: GatewayScenario if detailed {
            @display("p=770,245;is=s");
        }
        scenarioManager: ScenarioManager if interruptActuator {
            @display("p=620,245;is=s");
        }
}
