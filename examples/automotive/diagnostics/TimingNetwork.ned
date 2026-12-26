// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.diagnostics;

import inet.common.scenario.ScenarioManager;
import inet.node.ethernet.Eth100M;
import inet.node.tsn.TsnDevice;

// A separate gPTP ingress lets wheel data flow during loss of the time source.
network TimingNetwork extends ZonalNetwork
{
    submodules:
        timingFault: ScenarioManager { @display("p=490,45"); }
        grandmaster: TsnDevice { @display("p=80,430"); }
    connections:
        grandmaster.ethg++ <--> Eth100M <--> zone.ethg++;
}
