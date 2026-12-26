//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.networklayer.geonetworking;

import inet.common.SimpleModule;

//
// Routes unsigned packets by geographic position on a single ITS-G5 interface
// (ETSI TS 103 836-4-1).
//
// Single-Hop Broadcast (SHB) reaches direct neighbors. GeoBroadcast targets a
// circle, rectangle or ellipse. A relay can select a neighbor closer to the
// area or, when configured, hold the packet until a forwarding opportunity
// appears. Beacons announce a station's own position. The location table helps
// the router distinguish direct neighbors from other known stations.
//
// The router limits destination area, per-sender data rate and forwarding
// buffer usage. It maps traffic classes to access priorities with
// ~UserPriorityReq and passes the remaining lifetime to the MAC using
// ~TransmissionDeadlineReq.
//
// With `congestionEnabled` the router exchanges load measurements in single-hop
// packets. It combines reports from up to two hops away in
// `globalChannelBusyRatio` (ETSI TS 103 836-4-2).
//
// @see ~ItsPosition, ~Btp, ~ItsG5Interface, ~GeoNetworkingReq, ~GeoNetworkingInd, ~GeoNetworkingBasicHeader
//
simple GeoNetworking extends SimpleModule
{
    parameters:
        string positionModule = default("^.position"); // Module path to the local ~ItsPosition module providing coordinates and ITS timestamps.
        string interfaceModule = default("^.wlan"); // Module path to the bound network interface supplying the MAC address.
        int stationType = default(5); // ETSI ITS station type (0..31) encoded in `addressControl` (e.g., 5 = passenger car, 15 = RSU).
        bool mobile = default(true); // True for mobile stations (sets the Common Header mobility flag), false for stationary stations.
        bool beaconEnabled @mutable = default(true); // Enables periodic GeoNetworking Beacon transmissions when true (mutable at runtime).
        double beaconInterval @unit(s) = default(3s); // Base interval between periodic Beacon frames.
        double beaconJitter @unit(s) = default(this.beaconInterval / 4); // Maximum uniform random jitter added to Beacon scheduling.
        double locationLifetime @unit(s) = default(20s); // Validity duration of learned peer entries in the location table.
        bool congestionEnabled @mutable = default(false); // Enables ETSI TS 103 836-4-2 SHB congestion reporting and global CBR estimation (mutable at runtime).
        string localBusyRatioModule = default(""); // Module path emitting `localChannelBusyRatio` (required when `congestionEnabled` is true).
        string radioModule = default(""); // Module path to the ~IRadio with an isotropic antenna used for EIRP reporting (required when `congestionEnabled` is true).
        double maxAreaKm2 = default(10); // Maximum permitted GeoBroadcast destination area in square kilometers.
        double maxPacketDataRate @unit(Bps) = default(100000Bps); // Maximum smoothed incoming byte rate allowed per sender before rate limiting.
        int maxForwardingBufferBytes @unit(B) = default(1024kB); // Maximum byte capacity of the GeoBroadcast forwarding buffer.
        @class(GeoNetworking);
        @display("i=rodas/geonetworking");
        @signal[packetSentToUpper](type=inet::Packet); // Accepted payload, including geographic delivery metadata, before transport processing.
        @signal[packetDropped](type=inet::Packet); // Emitted when an outgoing or incoming packet fails validation, rate, area, buffer, or lifetime checks.
        @signal[geoBroadcastAreaMatched](type=bool); // Destination membership after duplicate filtering, with the transport packet as details.
        @signal[receivedPacketDataRate](type=double; unit=Bps); // Updated smoothed byte rate; signal details name the recorded source or forwarding sender MAC address.
        @signal[geoBroadcastForwarded](type=inet::Packet); // Emitted when a received GeoBroadcast is dispatched for forwarding, including after buffering.
        @signal[globalChannelBusyRatio](type=double); // Emitted every 100 ms when congestion reporting is enabled with the estimated two-hop global CBR in [0, 1] (or NaN).
        @statistic[globalChannelBusyRatio](record=vector; interpolationmode=sample-hold); // Recorded time series of the estimated global channel busy ratio.
    gates:
        input upperLayerIn; // Incoming upper-layer packets (e.g., from ~Btp) tagged with ~GeoNetworkingReq.
        output upperLayerOut; // Outgoing decoded SHB and GeoBroadcast payloads delivered to the upper layer with ~GeoNetworkingInd.
        input lowerLayerIn; // Incoming GeoNetworking packets received from the link layer.
        output lowerLayerOut; // Outgoing GeoNetworking packets sent to the bound ITS-G5 interface.
}
