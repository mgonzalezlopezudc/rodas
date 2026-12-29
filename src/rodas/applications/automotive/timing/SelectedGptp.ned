// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.automotive.timing;

import inet.linklayer.ieee8021as.Gptp;

// Two-port end-station experiment. Announce information is injected, not received.
module SelectedGptp extends Gptp
{
    parameters:
        string candidatePorts; // Comma-separated interface names, in local-port order
        string injections; // Semicolon-separated time,port,priority1,class,accuracy,variance,priority2,gm,steps,source,sourcePort,lifetime
        @class(::rodas::SelectedGptp);
        @signal[selectedPort](type=long);
        @signal[observedFollowUpPort](type=long);
        @statistic[selectedPort](source=selectedPort; record=vector; interpolationmode=sample-hold);
        @statistic[observedFollowUpPort](source=observedFollowUpPort; record=vector; interpolationmode=none);
}
