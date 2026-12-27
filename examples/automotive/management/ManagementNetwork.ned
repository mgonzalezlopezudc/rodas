// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.management;
import rodas.node.can.CanNode;
import rodas.physicallayer.wired.can.CanBus;
network ManagementNetwork
{
    submodules:
        bus: CanBus;
        body: CanNode;
        lock: CanNode;
        unrelated: CanNode;
        monitor: CanNode;
    connections:
        body.cang[0] <--> bus.port++;
        lock.cang[0] <--> bus.port++;
        unrelated.cang[0] <--> bus.port++;
        monitor.cang[0] <--> bus.port++;
}
