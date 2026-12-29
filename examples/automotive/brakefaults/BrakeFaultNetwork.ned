// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.brakefaults;

import inet.node.ethernet.Eth100M;
import rodas.examples.automotive.intersection.UrbanJunction;
import rodas.examples.automotive.acf.AcfNode;
import rodas.node.can.CanNode;

// The redundant gateway pair shares the endpoint CAN buses but has its own
// Ethernet link. It therefore protects the tunnel, not either CAN segment.
network BrakeFaultNetwork extends UrbanJunction
{
    parameters:
        bool redundant = default(false);
        bool canLoad = default(false);
    submodules:
        rival: CanNode if canLoad { @display("p=215,370"); }
        talkerBackup: AcfNode if redundant {
            address = "02:00:00:00:00:03";
            peer = "02:00:00:00:00:04";
            gateway.direction = "talker";
            @display("p=335,370");
        }
        listenerBackup: AcfNode if redundant {
            address = "02:00:00:00:00:04";
            peer = "02:00:00:00:00:03";
            gateway.direction = "listener";
            @display("p=555,370");
        }
    connections:
        rival.cang[0] <--> first.port++ if canLoad;
        first.port++ <--> talkerBackup.bus if redundant;
        talkerBackup.ethernet <--> Eth100M <--> listenerBackup.ethernet if redundant;
        listenerBackup.bus <--> second.port++ if redundant;
}
