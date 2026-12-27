// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.policing;

import inet.node.tsn.TsnDevice;
import inet.node.ethernet.Eth100M;
import rodas.examples.automotive.diagnostics.ZonalNetwork;
import rodas.examples.automotive.acf.AcfNode;
import rodas.node.can.CanNode;
import rodas.physicallayer.wired.can.CanBus;

network CameraNetwork extends ZonalNetwork
{
    parameters:
        bool tunnel = default(false);
    submodules:
        burst: TsnDevice { @display("p=80,440"); }
        source: CanNode if tunnel { @display("p=70,560"); }
        first: CanBus if tunnel { @display("p=175,560"); }
        talker: AcfNode if tunnel {
            address = "02:00:00:00:00:01";
            peer = "02:00:00:00:00:02";
            gateway.direction = "talker";
            @display("p=315,560");
        }
        listener: AcfNode if tunnel {
            address = "02:00:00:00:00:02";
            peer = "02:00:00:00:00:01";
            gateway.direction = "listener";
            @display("p=575,560");
        }
        second: CanBus if tunnel { @display("p=710,560"); }
        target: CanNode if tunnel { @display("p=825,560"); }
    connections:
        burst.ethg++ <--> Eth100M <--> zone.ethg++;
        source.cang[0] <--> first.port++ if tunnel;
        first.port++ <--> talker.bus if tunnel;
        talker.ethernet <--> Eth100M <--> zone.ethg++ if tunnel;
        backbone.ethg++ <--> Eth100M <--> listener.ethernet if tunnel;
        listener.bus <--> second.port++ if tunnel;
        second.port++ <--> target.cang[0] if tunnel;
}
