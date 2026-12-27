// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.recovery;
import rodas.node.can.CanNode;
import rodas.physicallayer.wired.can.CanBus;
import rodas.linklayer.lin.LinBus;
import rodas.linklayer.lin.LinNode;
import rodas.applications.automotive.management.LinDoorTrigger;
import inet.common.scenario.ScenarioManager;
import inet.networklayer.configurator.ipv4.Ipv4NetworkConfigurator;
import inet.node.inet.StandardHost;
import inet.node.ethernet.Eth100M;
network RecoveryNetwork
{
    submodules:
        configurator: Ipv4NetworkConfigurator;
        gateway: StandardHost;
        peer: StandardHost;
        lin: LinBus;
        door: LinNode;
        trigger: LinDoorTrigger;
        scenario: ScenarioManager;
        can: CanBus;
        body: CanNode;
        lock: CanNode;
        monitor: CanNode;
    connections:
        gateway.ethg++ <--> Eth100M <--> peer.ethg++;
        lin.port++ <--> door.bus;
        body.cang[0] <--> can.port++;
        lock.cang[0] <--> can.port++;
        monitor.cang[0] <--> can.port++;
}
