// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.cellular;

import inet.applications.contract.IApp;

// A sender forwards each local DENM submission; a receiver feeds its local service.
simple HazardApp like IApp
{
    parameters:
        @class(HazardApp);
        bool sender = default(false);
        bool subscribeSubmissions = default(false); // Enable when ITS-G5 also carries submissions.
        string denmModule;
        string peerCamModule = default(""); // With a recent CAM from the recipient, suppress the extra NR copy.
        int peerStationId = default(-1);
        double maxPeerSilence @unit(s) = default(500ms);
        string receiptPeer = default(""); // Peer UE for explicit delivery receipts over UDP.
        double receiptTimeout @unit(s) = default(24ms);
        @signal[receiptSent](type=long);
        @statistic[receiptSent](record=vector);
        @signal[receiptMatched](type=long);
        @statistic[receiptMatched](record=vector);
        bool tracePayload = default(false);
        @signal[mirrorSelected](type=long);
        @statistic[mirrorSelected](record=vector);
        @signal[cellularAccepted](type=long);
        @statistic[cellularAccepted](record=vector);
        @signal[peerSilence](type=simtime_t);
        @statistic[peerSilence](record=vector; unit=s);
        int localPort = default(5000);
        string destAddress = default("");
        int destPort = default(5000);
        @signal[hazardSent](type=long);
        @statistic[hazardSent](record=count,vector);
        @signal[hazardReceived](type=long);
        @statistic[hazardReceived](record=count,vector);
    gates:
        input socketIn;
        output socketOut;
        input in @directIn;
}

// Forwards to one configured IP recipient after the processing delay.
simple HazardRelay like IApp
{
    parameters:
        @class(HazardRelay);
        int localPort = default(5000);
        string destAddress;
        int destPort = default(5000);
        double processingDelay @unit(s) = default(0s);
        double outageStart @unit(s) = default(0s);
        double outageEnd @unit(s) = default(0s);
        @signal[outageDrop](type=long);
        @statistic[outageDrop](record=vector);
        int epochMilliseconds = default(0); // Must match the originating ITS timestamp epoch.
        string recipientPositionModule = default(""); // Optional ItsPosition of the recipient.
        double relevanceRadius @unit(m) = default(0m);
        @signal[hazardAtRelay](type=long);
        @statistic[hazardAtRelay](record=count,vector);
        @signal[hazardRelayed](type=long);
        @statistic[hazardRelayed](record=count,vector);
    gates:
        input socketIn;
        output socketOut;
}

// Refresh the lead brake action during its one-second hold in the comparative study.
simple WarningUpdates
{
    parameters:
        @class(WarningUpdates);
        @signal[offered](type=simtime_t);
        @signal[accepted](type=simtime_t);
        @statistic[offered](record=vector; unit=s);
        @statistic[accepted](record=vector; unit=s);
}
