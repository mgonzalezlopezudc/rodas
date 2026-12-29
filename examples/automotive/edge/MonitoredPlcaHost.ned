// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.edge;

import inet.node.ethernet.EthernetPlcaHost;
import rodas.physicallayer.wired.ethernet.PlcaStatus;

module MonitoredPlcaHost extends EthernetPlcaHost
{
    submodules:
        statusObserver: PlcaStatus { controlModule = "^.eth[0].plca"; }
}
