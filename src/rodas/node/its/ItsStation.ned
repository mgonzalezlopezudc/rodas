//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.node.its;

import rodas.applications.its.CamService;
import rodas.applications.its.DenmEventSource;
import rodas.applications.its.DenmService;
import rodas.applications.its.MapemService;
import rodas.applications.its.SpatemService;
import inet.common.packet.recorder.PcapRecorder;
import rodas.linklayer.ieee80211.ItsG5Interface;
import inet.mobility.contract.IMobility;
import inet.networklayer.common.InterfaceTable;
import rodas.networklayer.geonetworking.GeoNetworking;
import rodas.networklayer.geonetworking.ItsPosition;
import rodas.transportlayer.btp.Btp;

//
// Models an ITS-G5 station on one radio channel. Use the default passenger car
// (station type 5) or set `roadsideUnit = true` for a stationary roadside unit
// (type 15). These stations exchange unsigned messages.
//
// Follow a position report from ~CamService through ~Btp, the ~GeoNetworking
// router and the ~ItsG5Interface radio (`wlan`). A hazard warning from
// ~DenmService uses the same path but can travel via relays. ~ItsPosition
// converts the mobility model's coordinates into the position used by the
// services and the router.
//
// Neighboring stations share congestion reports by default. To let congestion
// also change how often the station generates position reports, enable
// `camCongestionFeedbackEnabled`. For intersections, enable ~MapemService for
// lane connections and ~SpatemService for traffic signals. To record frames,
// enable `captureEnabled`.
//
// @see ~ItsG5Interface, ~GeoNetworking, ~ItsPosition, ~Btp, ~CamService, ~DenmService, ~MapemService, ~SpatemService
//
module ItsStation
{
    parameters:
        int stationId = default(componentId()); // Originating 32-bit ITS station ID; override to assign a fixed on-wire identifier.
        bool roadsideUnit = default(false); // Configures RSU behavior (station type 15, non-mobile GN, and ~DenmEventSource) when true, or vehicle behavior when false.
        int stationType = default(roadsideUnit ? 15 : 5); // GeoNetworking station type. Override for a VRU using VAM instead of CAM.
        bool globalCongestionEnabled = default(true); // Enables ETSI TS 103 836-4-2 global CBR exchange between ~GeoNetworking and ~ItsG5Dcc.
        bool camCongestionFeedbackEnabled = default(false); // Feeds ~ItsG5Dcc effective CBR back to ~CamService to adapt the minimum CAM generation interval.
        bool mapemEnabled = default(false); // Instantiates ~MapemService and binds BTP port 2003 when true.
        bool spatemEnabled = default(false); // Instantiates ~SpatemService and binds BTP port 2004 when true.
        bool legacyGeoNetworking = default(false); // When true on profile 2, defaults outgoing GeoNetworking (EtherType `0x8947`) frames to `ITS_G5_NON_NGV_10`.
        bool captureEnabled = default(false); // Instantiates a ~PcapRecorder capturing IEEE 802.11 MAC frames on `wlan` when true.
        string coordinateSystemModule = default("^.^.coordinateSystem"); // Module path to the scene ~IGeographicCoordinateSystem passed to ~ItsPosition.
        string osgModel = default(""); // Optional 3D OSG model file path for visualization.
        string osgModelColor = default(""); // Optional color tint applied to the 3D OSG model.
        @networkNode;
        @display("bgb=-,-,#f4f7fa,#b8c5d0,1;i=rodas/its_station");
    submodules:
        mobility: <default("StationaryMobility")> like IMobility {
            @display("p=100,505");
        }
        interfaceTable: InterfaceTable {
            @display("p=760,405");
        }
        position: ItsPosition {
            mobilityModule = "^.mobility";
            coordinateSystemModule = parent.coordinateSystemModule;
            @display("p=100,405");
        }
        wlan: ItsG5Interface {
            interfaceTableModule = absPath("^.interfaceTable");
            radio.antenna.mobilityModule = "^.^.^.mobility";
            llc.legacyEtherType = parent.legacyGeoNetworking && this.profile == 2 ? 0x8947 : -1;
            dcc.globalBusyRatioModule = parent.globalCongestionEnabled ? "^.^.router" : "";
            @display("p=475,505");
        }
        router: GeoNetworking {
            positionModule = "^.position";
            interfaceModule = "^.wlan";
            mobile = !parent.roadsideUnit;
            stationType = parent.stationType;
            congestionEnabled = default(parent.globalCongestionEnabled);
            radioModule = parent.globalCongestionEnabled ? "^.wlan.radio" : "";
            localBusyRatioModule = parent.globalCongestionEnabled ?
                (parent.wlan.profile == 1 ? "^.wlan.localBusyRatio" : "^.wlan.radioEnvironmentMeasurement") : "";
            @display("p=335,405");
        }
        btp: Btp {
            localPorts = default(parent.mapemEnabled ? (parent.spatemEnabled ? [2001, 2002, 2003, 2004] : [2001, 2002, 2003]) :
                (parent.spatemEnabled ? [2001, 2002, 2004] : [2001, 2002]));
            @display("p=430,300;is=l");
        }
        cam: CamService {
            stationId = parent.stationId;
            roadsideUnit = parent.roadsideUnit;
            positionModule = "^.position";
            radioModule = "^.wlan.radio";
            congestionSourceModule = parent.camCongestionFeedbackEnabled && parent.wlan.dccEnabled ? "^.wlan.dcc" : "";
            @display("p=235,135");
        }
        denm: DenmService {
            stationId = parent.stationId;
            roadsideUnit = parent.roadsideUnit;
            positionModule = "^.position";
            @display("p=625,135");
        }
        mapem: MapemService if mapemEnabled {
            stationId = parent.stationId;
            @display("p=100,135");
        }
        spatem: SpatemService if spatemEnabled {
            stationId = parent.stationId;
            @display("p=760,135");
        }
        eventSource: DenmEventSource if roadsideUnit {
            denmModule = "^.denm";
            @display("p=625,45");
        }
        pcapRecorder: PcapRecorder if captureEnabled {
            moduleNamePatterns = "wlan";
            receivingSignalNames = "";
            dumpProtocols = "ieee80211mac";
            verbose = false;
            @display("p=760,505");
        }
    connections allowunconnected:
        cam.lowerLayerOut --> btp.upperLayerIn++;
        cam.lowerLayerIn <-- btp.upperLayerOut++;
        denm.lowerLayerOut --> btp.upperLayerIn++;
        denm.lowerLayerIn <-- btp.upperLayerOut++;
        mapem.lowerLayerOut --> btp.upperLayerIn++ if mapemEnabled;
        mapem.lowerLayerIn <-- btp.upperLayerOut++ if mapemEnabled;
        spatem.lowerLayerOut --> btp.upperLayerIn++ if spatemEnabled;
        spatem.lowerLayerIn <-- btp.upperLayerOut++ if spatemEnabled;
        btp.lowerLayerOut --> router.upperLayerIn;
        router.upperLayerOut --> btp.lowerLayerIn;
        router.lowerLayerOut --> wlan.upperLayerIn;
        wlan.upperLayerOut --> router.lowerLayerIn;
}
