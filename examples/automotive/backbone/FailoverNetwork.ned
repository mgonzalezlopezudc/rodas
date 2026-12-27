// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.backbone;

import rodas.examples.automotive.diagnostics.ZonalNetwork;
import inet.common.scenario.ScenarioManager;
import inet.node.ethernet.Eth100M;
import inet.node.tsn.TsnDevice;

// Two independent gPTP domains feed a scripted MultiClock selection.
network FailoverNetwork extends ZonalNetwork
{
    submodules:
        timingFault: ScenarioManager;
        grandmaster: TsnDevice;
        backup: TsnDevice;
    connections:
        grandmaster.ethg++ <--> Eth100M <--> zone.ethg++;
        backup.ethg++ <--> Eth100M <--> zone.ethg++;
}
