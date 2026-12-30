// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.authentication;
import rodas.node.can.CanNode;
import rodas.physicallayer.wired.can.CanBus;
network Sync30
{
    submodules:
        bus: CanBus;
        manager: CanNode;
        source: CanNode;
        receiver: CanNode;
        monitor: CanNode;
    connections:
        manager.cang[0] <--> bus.port++;
        source.cang[0] <--> bus.port++;
        receiver.cang[0] <--> bus.port++;
        monitor.cang[0] <--> bus.port++;
}
