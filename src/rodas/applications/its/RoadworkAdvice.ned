// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.its;
import inet.common.SimpleModule;

// Roadwork experiment with an optional simulation signature; standardIvim selects a restricted IVIM profile.
// Publisher sends an initial advice, update, cancellation and old replay.
// Receiver retains cancellation precedence until the original validity ends.
simple RoadworkAdvice extends SimpleModule
{
    parameters:
        bool publisher = default(false);
        int port = default(60003);
        bool standardIvim = default(false); // Restricted IVIM roadwork profile.
        int ivimReferenceLatitude = default(0); // 1e-7 degrees; local eastward road.
        int ivimReferenceLongitude = default(0); // 1e-7 degrees.
        int ivimDirection = default(0); // 0 same, 1 opposite, 2 both.
        int ivimAdditionalSpeedKph = default(0); // 0 omits a second sign.
        bool receiveRevocations = default(false); // Synthetic root-signed RVR1 notices on the IVIM simulation channel.
        string ivimRevokedKey = default(""); // Hex Ed25519 public key file for one simulation subject.
        double ivimRevokeAt @unit(s) = default(-1s); // Reject this key at or after this simulation time.
        string ivimTrustRoot = default(""); // Empty disables the simulation envelope.
        string ivimCredential = default("");
        int ivimAllowedStation = default(100); // Local allowlist of one signed station.
        string ivimPeerFile = default(""); // Publisher input: one complete BTP payload in hex per scheduled emission.
        double ivimHalfWidth @unit(m) = default(0m); // Positive selects a finite local east/north segment corridor.
        string ivimTraceFile = default(""); // Publisher payloads, before the envelope.
        int ivimEpochMilliseconds = default(710000000000); // Milliseconds since 2004-01-01 UTC.
        int providerId = default(100);
        int messageId = default(1);
        double firstAt @unit(s) = default(500ms);
        double updateAt @unit(s) = default(1500ms);
        double cancelAt @unit(s) = default(3s);
        double replayAt @unit(s) = default(3500ms);
        double validUntil @unit(s) = default(5s);
        double cancellationValidUntil @unit(s) = default(-1s); // -1 uses validUntil.
        bool sendCancellation = default(true);
        double zoneStart @unit(m) = default(0m);
        double zoneEnd @unit(m) = default(150m);
        double initialSpeedLimit @unit(mps) = default(6mps);
        double speedLimit @unit(mps) = default(4mps);
        string mobilityModule = default("^.mobility");
        string managerModule = default("^.^.sumoManager");
        @class(RoadworkAdvice);
        @signal[revocationResult](type=long); // 0 invalid, 1 newly revoked, 2 already revoked
        @statistic[revocationResult](record=vector);
        @signal[ivimTrustRejected](type=long); // 1 invalid envelope, 2 station outside allowlist, 3 revoked subject key
        @statistic[ivimTrustRejected](record=vector);
        @signal[submitted](type=long);
        @signal[accepted](type=long);
        @signal[activeLimit](type=double);
        @signal[vehicleSpeed](type=double);
        @statistic[submitted](record=count,vector);
        @statistic[accepted](record=count,vector);
        @statistic[activeLimit](record=vector; unit=mps);
        @statistic[vehicleSpeed](record=vector; unit=mps);
    gates:
        input lowerLayerIn;
        output lowerLayerOut;
}
