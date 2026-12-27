// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.authentication;

import inet.node.ethernet.Eth100M;
import rodas.applications.automotive.vehicle.BrakeProcessor;
import rodas.applications.automotive.vehicle.BrakeCommandSink;
import rodas.applications.automotive.vehicle.VehicleCommandAdapter;
import rodas.examples.automotive.connected.ConnectedVehicle;
import rodas.examples.automotive.platform.BrakeCanReceiver;
import rodas.examples.automotive.acf.AcfNode;
import rodas.node.can.CanNode;
import rodas.physicallayer.wired.can.CanBus;

network BrakeExperiment extends ConnectedVehicle
{
    parameters:
        bool tunnel = default(false);
        bool secure = default(false);
        bool e2e = default(false);
        int unitSize @unit(B) = (secure ? 4B : 0B) + (e2e ? 12B : 8B);
        **.authenticated = this.secure;
        **.protectedSnapshot = this.e2e;
    submodules:
        generate: BrakeProcessor { @display("p=100,350"); }
        verify: BrakeProcessor { @display("p=725,350"); }
        source: CanNode if !detailed { @display("p=100,470"); }
        first: CanBus if !detailed { @display("p=210,470"); }
        talker: AcfNode if tunnel {
            address = "02:00:00:00:00:01";
            peer = "02:00:00:00:00:02";
            gateway.direction = "talker";
            @display("p=305,470");
        }
        listener: AcfNode if tunnel {
            address = "02:00:00:00:00:02";
            peer = "02:00:00:00:00:01";
            gateway.direction = "listener";
            @display("p=430,470");
        }
        second: CanBus if tunnel { @display("p=525,470"); }
        receiver: BrakeCanReceiver if !detailed { @display("p=620,470"); }
        strip: VehicleCommandAdapter if !detailed {
            commandBytes = parent.unitSize;
            @display("p=725,470");
        }
        sink: BrakeCommandSink if !detailed {
            transport = parent.tunnel ? "ACF" : "CAN";
            processorModule = "^.verify";
            @display("p=725,410");
        }
    connections:
        source.cang[0] <--> first.port++ if !detailed;
        first.port++ <--> receiver.canBus if !detailed && !tunnel;
        first.port++ <--> talker.bus if tunnel;
        talker.ethernet <--> Eth100M <--> listener.ethernet if tunnel;
        listener.bus <--> second.port++ if tunnel;
        second.port++ <--> receiver.canBus if tunnel;
        receiver.out --> strip.in if !detailed;
        strip.out++ --> sink.in if !detailed;
}
