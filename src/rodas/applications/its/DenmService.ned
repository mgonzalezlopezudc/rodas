//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.applications.its;

import inet.common.SimpleModule;

//
// Distributes warnings using Decentralized Environmental Notification Messages
// (DENMs) under ETSI TS 103 831 Release 2.
//
// An event source such as ~DenmEventSource starts a warning. The service can
// repeat it, update its details or cancel it. A ~DenmPacket travels on BTP-B
// port 2002 using ~GeoNetworking GeoBroadcast to reach the destination area.
//
// The receiver tracks each event by its action identifier, filters duplicate
// and outdated reports, and removes expired warnings. Several received packets
// can therefore describe one event.
//
// @see ~DenmEventSource, ~DenmPacket, ~ItsPosition, ~Btp, ~GeoNetworking
//
simple DenmService extends SimpleModule
{
    parameters:
        bool tracePayload = default(false); // log the encoded warning for bearer comparisons
        string sidelinkModule = default(""); // Optional direct experimental bearer instead of BTP for outgoing DENMs
        int stationId = default(0); // Originating 32-bit ETSI ITS station identifier.
        bool roadsideUnit = default(false); // Sets originating station type to RSU (15) when true or vehicle (5) when false.
        string positionModule = default("^.position"); // Module path to ~ItsPosition providing ITS timestamps.
        int trafficClass = default(0); // GeoNetworking traffic class (0..3) assigned to outgoing DENMs.
        @class(DenmService);
        @display("i=rodas/its_denm");
        @signal[denmSubmitted](type=inet::Packet); // Emitted whenever an originated, updated, repeated, or cancelled DENM is submitted to the selected bearer.
        @signal[denmReceived](type=inet::Packet); // Emitted when a non-duplicate, valid incoming DENM is accepted.
        @signal[denmExpired](type=long); // Expired sequence number, with full action ID in DenmService::Expiration details.
        @statistic[denmSubmitted](record=count); // Total number of DENM packets submitted to the selected bearer.
        @statistic[denmReceived](record=count); // Total number of valid, non-duplicate DENMs received.
        @statistic[denmExpired](record=count); // Total number of expired received DENM entries.
    gates:
        input sidelinkIn @directIn;
        input lowerLayerIn; // Incoming DENM packets delivered by ~Btp on port 2002.
        output lowerLayerOut; // Outgoing DENM packets submitted to ~Btp on port 2002.
}
