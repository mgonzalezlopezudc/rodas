// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.automotive.timing;

import inet.linklayer.ieee8021as.Gptp;

// Two-port end-station experiment with injected or received Announce information.
module SelectedGptp extends Gptp
{
    parameters:
        string candidatePorts; // Comma-separated interface names, in local-port order
        int requiredAnnounces = default(1); // Identical consecutive priority vectors before selection
        bool wireAnnounce = default(false);
        bool measurePeerDelay = default(false); // Enable INET peer-delay measurement on the selected port
        bool dropFirstFollowUp = default(false); // Fault injection at receiver
        double syncPairTimeout @unit(s) = default(2ms); // Bound waiting for Follow_Up
        double announceLifetime @unit(s) = default(300ms);
        string injections = default(""); // Semicolon-separated time,port,priority1,class,accuracy,variance,priority2,gm,steps,source,sourcePort,lifetime
        @class(::rodas::SelectedGptp);
        @signal[selectionDeferred](type=long);
        @statistic[selectionDeferred](source=selectionDeferred; record=vector; interpolationmode=none);
        @signal[peerDelayPort](type=long);
        @statistic[peerDelayPort](source=peerDelayPort; record=vector; interpolationmode=none);
        @signal[receivedAnnouncePort](type=long);
        @statistic[receivedAnnouncePort](source=receivedAnnouncePort; record=vector; interpolationmode=none);
        @signal[selectedPort](type=long);
        @signal[observedFollowUpPort](type=long);
        @statistic[selectedPort](source=selectedPort; record=vector; interpolationmode=sample-hold);
        @statistic[observedFollowUpPort](source=observedFollowUpPort; record=vector; interpolationmode=none);
}
