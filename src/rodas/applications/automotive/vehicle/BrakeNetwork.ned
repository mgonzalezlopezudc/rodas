//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.applications.automotive.vehicle;

import rodas.applications.canapp.CanApp;
import rodas.applications.flexray.FlexRayDemoApp;
import inet.common.SimpleModule;

// Send an eight-byte CAN data frame for an electronic brake warning or,
// when enabled, a crossing risk. By default the first accepted warning
// triggers one frame. Multi-event mode sends the combined state on each change.
simple BrakeCanApp extends CanApp
{
    parameters:
        string denmModule = default("^.^.rear.denm");
        string perceptionModule = default(""); // Use local risk instead of DENM in authenticated multi-event mode.
        bool renewable = default(false); // Each local risk=1 renews braking and risk=0 cancels it. Otherwise latch the first risk=1.
        double commandLifetime @unit(s) = default(5s); // Local snapshot lifetime from generation, in whole milliseconds.
        string directSinkModule = default(""); // Ideal comparison only. Send the local snapshot directly to an idealControl sink.
        string crossingDetectorModule = default(""); // Optional local crossingRisk source sharing the single-command latch with DENM.
        bool acceptCrossingRisk = default(false); // Also brake for crossingCollisionRisk (97/2) in a dedicated approach scenario.
        string verifiedFreshnessFile = default(""); // Optional single-writer receiver checkpoint.
        string freshnessReservationFile = default(""); // Optional single-writer simulated reservation file.
        int freshnessReservationSize = default(0); // Optional simulated durable transmit counter fence, 1..8.
        bool authenticated = default(false); // SecOC experiment with a retained freshness counter
        double trustedUpdateAt @unit(s) = default(-1s); // Applied at the next security operation
        int trustedFreshness = default(0); // Lower bound from the simulated trusted manager
        bool rotateKey = default(false); // Select the second public experiment key at update
        int initialFreshness = default(0); // Trusted startup state, retained across warm restarts.
        string processorModule = default(""); // Optional BrakeProcessor
        bool protectedSnapshot = default(false);
        int dataId = default(4660);
        bool multiEvent = default(false); // Encode active warnings and cancellations as numbered snapshots.
        double deceleration @unit(mps2) = default(4.5mps2); // Requested magnitude in 0.1 m/s² increments (0.1 to 12.7).
        startTime = -1s;
        frameFormat = default("cbff");
        dlc = -1;
        payloadLength = (this.protectedSnapshot ? 12B : 8B) + (this.authenticated ? 4B : 0B);
        string simulationFault = default("") @enum("",badTag,badChecksum,repeat,repeatCounter,drop);
        double timestampOffset @unit(s) = default(0s); // Fixed local-perception source-clock error, in whole milliseconds; expiry uses this timestamp.
        int faultSerial = default(4);
        payloadPattern = "constant";
        fillByte = 170;
        rtr = false;
        autoReplyRtr = false;
        useIsoTp = false;
        @class(::inet::automotive::BrakeCanApp);
        @display("i=rodas/brake_actuator");
        @lifecycleSupport;
        @signal[brakeCommand](type=long);
        @signal[brakeCommandSerial](type=long); // Snapshot serial. DENM-triggered snapshots carry the warning in details.
        @signal[brakeActionCount](type=long); // Number of active warning IDs in each outgoing snapshot.
        @statistic[brakeCommand](record=vector,count);
        @statistic[brakeCommandSerial](record=vector);
        @statistic[brakeActionCount](record=vector);
    gates:
        input completedJob @directIn;
}

// Apply brake requests from the configured FlexRay slot. The default profile
// holds the first fixed request once. In multi-event mode the latest valid
// snapshot replaces the target and retains its original expiration time.
simple BrakeActuator extends FlexRayDemoApp
{
    parameters:
        string mobilityModule = default("^.^.^.rear.mobility");
        double holdTime @unit(s) = default(1s); // Used only in single-command mode.
        string managerCheckpoint = default(""); // Hex counter and full CMAC from the external simulation manager.
        string verifiedFreshnessFile = default(""); // Optional single-writer receiver checkpoint.
        string freshnessReservationFile = default(""); // Optional single-writer simulated reservation file.
        int freshnessReservationSize = default(0); // Optional simulated durable transmit counter fence, 1..8.
        bool authenticated = default(false); // SecOC experiment with a retained freshness counter
        double trustedUpdateAt @unit(s) = default(-1s); // Applied at the next security operation
        int trustedFreshness = default(0); // Lower bound from the simulated trusted manager
        bool rotateKey = default(false); // Select the second public experiment key at update
        int initialFreshness = default(0); // Trusted startup state, retained across warm restarts.
        string processorModule = default(""); // Optional BrakeProcessor
        bool protectedSnapshot = default(false);
        int dataId = default(4660);
        bool multiEvent = default(false);
        bool bypassProtection = default(false);
        @signal[authenticationResult](type=long);
        @statistic[authenticationResult](record=vector);
        @signal[profileResult](type=long);
        @signal[receiverState](type=long);
        @statistic[profileResult](record=vector);
        @statistic[receiverState](record=vector);
        int brakeSlot = default(3); // FlexRay slot containing brake commands.
        int brakeChannel = default(0); // A (0), B (1), or either (-1) with duplicate suppression.
        double actuatorDelay @unit(s) = default(0s); // Acceptance to braking onset in multi-event mode.
        bool physicalBraking = default(false); // Enable the friction-limited jerk ramp.
        double roadFriction = default(1); // Dimensionless tire-road friction coefficient.
        double maxBrakeDeceleration @unit(mps2) = default(12.7mps2); // Actuator saturation.
        double brakeJerk = default(10); // Positive deceleration ramp rate, in m/s³.
        @signal[estimatedStoppingDistance](type=double);
        @statistic[estimatedStoppingDistance](unit=m; record=vector);
        @signal[brakeSaturated](type=long);
        @statistic[brakeSaturated](record=vector);
        double controlInterval @unit(s) = default(10ms); // Time between speed cap updates in multi-event mode.
        @class(::inet::automotive::BrakeActuator);
        @display("i=rodas/brake_actuator");
        @lifecycleSupport;
        @signal[brakeApplied](type=long);
        @signal[brakeReleased](type=long);
        @signal[brakeSerial](type=long); // Details carry the accepted command packet.
        @statistic[brakeApplied](record=vector,count);
        @statistic[brakeReleased](record=vector,count);
        @statistic[brakeSerial](record=vector);
    gates:
        input completedJob @directIn;
}

// Apply the same numbered brake snapshots as ~BrakeActuator after a
// transport adapter has removed the CAN or Ethernet header. Retransmitted
// snapshots do not restart the braking ramp or extend the deadline.
simple BrakeCommandSink extends SimpleModule
{
    parameters:
        string mobilityModule = default("^.rear.mobility");
        string managerCheckpoint = default(""); // Hex counter and full CMAC from the external simulation manager.
        string verifiedFreshnessFile = default(""); // Optional single-writer receiver checkpoint.
        string freshnessReservationFile = default(""); // Optional single-writer simulated reservation file.
        int freshnessReservationSize = default(0); // Optional simulated durable transmit counter fence, 1..8.
        bool authenticated = default(false); // SecOC experiment with a retained freshness counter
        double trustedUpdateAt @unit(s) = default(-1s); // Applied at the next security operation
        int trustedFreshness = default(0); // Lower bound from the simulated trusted manager
        bool rotateKey = default(false); // Select the second public experiment key at update
        int initialFreshness = default(0); // Trusted startup state, retained across warm restarts.
        string processorModule = default(""); // Optional BrakeProcessor
        bool protectedSnapshot = default(false);
        bool bypassProtection = default(false);
        int dataId = default(4660);
        @signal[authenticationResult](type=long);
        @statistic[authenticationResult](record=vector);
        @signal[profileResult](type=long);
        @signal[receiverState](type=long);
        @statistic[profileResult](record=vector);
        @statistic[receiverState](record=vector);
        bool idealControl = default(false); // Accept only direct snapshots, bypassing transport, processing and verification.
        double actuatorDelay @unit(s) = default(0s); // Delay from acceptance to the start of the braking ramp.
        bool physicalBraking = default(false); // Enable the friction-limited jerk ramp.
        double roadFriction = default(1); // Dimensionless tire-road friction coefficient.
        double maxBrakeDeceleration @unit(mps2) = default(12.7mps2); // Actuator saturation.
        double brakeJerk = default(10); // Positive deceleration ramp rate, in m/s³.
        @signal[estimatedStoppingDistance](type=double);
        @statistic[estimatedStoppingDistance](unit=m; record=vector);
        @signal[brakeSaturated](type=long);
        @statistic[brakeSaturated](record=vector);
        string transport = default("Ethernet"); // Transport name in event logs.
        double controlInterval @unit(s) = default(10ms); // Time between speed cap updates.
        @class(::inet::automotive::BrakeCommandSink);
        @display("i=rodas/brake_actuator");
        @lifecycleSupport;
        @signal[brakeApplied](type=long);
        @signal[brakeReleased](type=long);
        @signal[brakeSerial](type=long); // Details carry the accepted command packet.
        @statistic[brakeApplied](record=vector,count);
        @statistic[brakeReleased](record=vector,count);
        @statistic[brakeSerial](record=vector);
    gates:
        input in; // Eight or twelve bytes plus the optional four-byte security suffix.
        input completedJob @directIn;
        input idealIn @directIn;
}

// Independent CAN FD freshness synchronization experiment.
simple FreshnessCanApp extends CanApp
{
    parameters:
        @class(::inet::automotive::FreshnessCanApp);
        int initialFreshness = default(0);
        string managerRecord = default("");
        string verifiedFreshnessFile = default("");
        string freshnessReservationFile = default("");
        int freshnessReservationSize = default(0);
        double trustedUpdateAt @unit(s) = default(-1s);
        int trustedFreshness = default(0);
        bool rotateKey = default(false);
        @signal[managerResult](type=long);
        @signal[brakeResult](type=long);
        @statistic[managerResult](record=vector);
        @statistic[brakeResult](record=vector);
}
