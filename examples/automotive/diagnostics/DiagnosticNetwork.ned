// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.diagnostics;

import inet.networklayer.configurator.ipv4.Ipv4NetworkConfigurator;
import inet.node.ethernet.Eth100M;
import inet.node.inet.StandardHost;
import rodas.node.can.CanNode;
import rodas.physicallayer.wired.can.CanBus;

network DiagnosticNetwork
{
    parameters:
        bool arbitration = default(false);
        bool ip = default(true);
        bool canBus = default(false);
    submodules:
        configurator: Ipv4NetworkConfigurator if ip;
        tester: StandardHost if ip;
        gateway: StandardHost if ip;
        preceding: CanNode if arbitration;
        brake: CanNode if arbitration;
        sink: CanNode if arbitration;
        bus: CanBus if canBus;
        adapter: CanNode if canBus;
        ecu: CanNode if canBus;
    connections:
        tester.ethg++ <--> Eth100M <--> gateway.ethg++ if ip;
        preceding.cang[0] <--> bus.port++ if arbitration;
        brake.cang[0] <--> bus.port++ if arbitration;
        sink.cang[0] <--> bus.port++ if arbitration;
        adapter.cang[0] <--> bus.port++ if canBus;
        ecu.cang[0] <--> bus.port++ if canBus;
}
