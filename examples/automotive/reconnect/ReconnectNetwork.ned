// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.reconnect;

import rodas.node.can.CanNode;
import rodas.physicallayer.wired.can.CanBus;

// The monitor hears both directions, independently of the brake filter.
network ReconnectNetwork
{
    parameters:
        bool inject = default(false);
    submodules:
        injector: CanNode if inject { @display("p=300,320"); }
        bus: CanBus { @display("p=300,200"); }
        source: CanNode { @display("p=120,80"); }
        second: CanNode;
        target: CanNode { @display("p=480,80"); }
        brake: CanNode { @display("p=120,320"); }
        actuator: CanNode { @display("p=480,320"); }
        monitor: CanNode { @display("p=300,80"); }
    connections:
        injector.cang[0] <--> bus.port++ if inject;
        source.cang[0] <--> bus.port++;
        target.cang[0] <--> bus.port++;
        second.cang[0] <--> bus.port++;
        brake.cang[0] <--> bus.port++;
        actuator.cang[0] <--> bus.port++;
        monitor.cang[0] <--> bus.port++;
}
