//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.examples.automotive.awareness;

import rodas.applications.its.CamStoppedVehicleDetector;
import rodas.applications.its.PerceptionService;
import rodas.applications.its.VamService;
import inet.common.geometry.common.SimpleGeographicCoordinateSystem;
import rodas.node.its.ItsStation;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;

// Keep the first two inherited BTP gate pairs for CAM and DENM.
module PerceptionStation extends ItsStation
{
    parameters:
        mapemEnabled = false;
        spatemEnabled = false;
        btp.localPorts = [2001, 2002, 2018, 60002];
        @display("bgb=720,700,#f4f7fa,#b8c5d0,1");
    submodules:
        vam: VamService {
            stationType = parent.stationType;
            stationId = parent.stationId;
            @display("p=75,505");
        }
        cpm: PerceptionService {
            service = "cpm";
            stationId = parent.stationId;
            @display("p=75,615");
        }
        detector: CamStoppedVehicleDetector if roadsideUnit {
            @display("p=450,505");
        }
    connections:
        vam.lowerLayerOut --> btp.upperLayerIn++;
        vam.lowerLayerIn <-- btp.upperLayerOut++;
        cpm.lowerLayerOut --> btp.upperLayerIn++;
        cpm.lowerLayerIn <-- btp.upperLayerOut++;
}

// A pedestrian transmits self-reports while an independent roadside sensor
// samples both the pedestrian and the vehicle advertising via CAM.
network TrafficAwareness
{
    parameters:
        @display("bgb=680,270,#f4f7fa,#b8c5d0,1");
    submodules:
        coordinateSystem: SimpleGeographicCoordinateSystem {
            sceneLatitude = 42deg;
            sceneLongitude = -8deg;
            @display("p=200,60");
        }
        radioMedium: Ieee80211ScalarRadioMedium {
            @display("p=480,60");
        }
        pedestrian: PerceptionStation {
            stationId = 101;
            stationType = 1;
            @display("p=100,180;i=automotive/realistic/pedestrian");
        }
        roadside: PerceptionStation {
            stationId = 102;
            roadsideUnit = true;
            @display("p=260,180;i=automotive/realistic/roadside");
        }
        vehicle: ItsStation {
            @display("p=420,180;i=automotive/realistic/vehicle");
            stationId = 103;
        }
        receiver: PerceptionStation {
            @display("p=580,180;i=automotive/realistic/vehicle");
            stationId = 104;
        }
}
