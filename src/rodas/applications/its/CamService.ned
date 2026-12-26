//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.applications.its;

import inet.common.SimpleModule;

//
// Shares a station's position and motion in Cooperative Awareness Messages
// (CAMs) under ETSI TS 103 900 Release 2.
//
// A vehicle periodically checks ~ItsPosition. Changes of more than 4 degrees in
// heading, 4 m in position or 0.5 m/s in speed can trigger a report. The
// reference is the last CAM that started radio transmission.
// ~CamTransmissionTag identifies that packet even if newer reports are already
// waiting.
//
// A timer also triggers reports. The vehicle respects `dccMinimumInterval` and
// a maximum interval of 1 s. If `congestionSourceModule` supplies a busy ratio
// above 0.62, congestion feedback increases the minimum toward 1 s. A roadside
// unit instead uses `roadsideInterval`.
//
// ~CamPacket travels on BTP-B port 2001 using ~GeoNetworking Single-Hop
// Broadcast with a 1 s lifetime. Generating a report and starting its radio
// transmission are separate events.
//
// @see ~CamPacket, ~CamTransmissionTag, ~ItsPosition, ~ItsG5Dcc, ~Btp, ~GeoNetworking
//
simple CamService extends SimpleModule
{
    parameters:
        bool generationEnabled = default(true); // Enables periodic CAM generation when true; incoming CAM reception remains active either way.
        int stationId = default(0); // Originating 32-bit ETSI ITS station identifier.
        bool roadsideUnit = default(false); // Selects fixed-rate RSU mode (station type 15) when true, or kinematic vehicle mode (station type 5) when false.
        string positionModule = default("^.position"); // Module path to ~ItsPosition providing coordinates, kinematics, and ITS timestamps.
        string radioModule = default("^.wlan.radio"); // Module path to the local radio monitored for `transmissionStarted` events of generated CAMs.
        string congestionSourceModule = default(""); // Optional ~ItsG5Dcc module path supplying `effectiveChannelBusyRatio` for vehicle CAM rate adaptation.
        int trafficClass = default(2); // GeoNetworking traffic class (0..3) assigned to outgoing CAMs.
        double positionUpdateInterval @unit(s) = default(0s); // Zero reads position at each generation check. Vehicles may hold periodic fixes from startup for intervals up to 32766 ms.
        double checkInterval @unit(s) = default(100ms); // Periodic kinematic evaluation interval in `(0, 100ms]`.
        double dccMinimumInterval @unit(s) = default(100ms); // Baseline minimum CAM generation interval in `[100ms, 1s]`.
        double roadsideInterval @unit(s) = default(500ms); // Fixed CAM transmission interval in RSU mode (must be >= `500ms`).
        @class(CamService);
        @display("i=rodas/its_cam");
        @signal[camPositionSampled](type=long); // TimestampIts in milliseconds from the position provider, before triggering a CAM.
        @signal[camGenerated](type=inet::Packet); // Emitted when a CAM is generated and submitted to BTP.
        @signal[camTransmitted](type=inet::Packet); // Emitted when a generated CAM begins PHY transmission on the radio.
        @signal[camReceived](type=inet::Packet); // Emitted when a valid incoming CAM is decoded from BTP-B.
        @statistic[camPositionSampled](record=vector?); // Position timestamps at generation checks, in milliseconds.
        @statistic[camGenerated](record=count); // Total number of CAMs generated and submitted.
        @statistic[camTransmitted](record=count); // Total number of generated CAMs whose PHY transmission started.
        @statistic[camReceived](record=count); // Total number of valid CAMs received from peer stations.
    gates:
        input lowerLayerIn; // Incoming CAM packets delivered by ~Btp on port 2001.
        output lowerLayerOut; // Outgoing CAM packets submitted to ~Btp on port 2001.
}
