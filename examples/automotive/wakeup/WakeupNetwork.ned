// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.wakeup;
import rodas.node.can.CanNode;
import rodas.physicallayer.wired.can.CanBus;
import rodas.linklayer.lin.LinBus;
import rodas.linklayer.lin.LinNode;
import rodas.applications.automotive.management.LinDoorTrigger;
import inet.common.scenario.ScenarioManager;
network WakeupNetwork
{
    submodules:
        lin: LinBus;
        door: LinNode;
        trigger: LinDoorTrigger;
        scenario: ScenarioManager;
        can: CanBus;
        body: CanNode;
        lock: CanNode;
        monitor: CanNode;
    connections:
        lin.port++ <--> door.bus;
        body.cang[0] <--> can.port++;
        lock.cang[0] <--> can.port++;
        monitor.cang[0] <--> can.port++;
}
