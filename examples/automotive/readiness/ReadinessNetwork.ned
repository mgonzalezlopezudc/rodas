// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.readiness;

import rodas.node.can.CanNode;
import rodas.physicallayer.wired.can.CanBus;

network ReadinessNetwork
{
    submodules:
        sender: CanNode;
        receiver: CanNode;
        monitor: CanNode;
        bus: CanBus;
    connections:
        sender.cang[0] <--> bus.port++;
        receiver.cang[0] <--> bus.port++;
        monitor.cang[0] <--> bus.port++;
}
