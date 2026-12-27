// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.vehicle;

import inet.networklayer.configurator.ipv4.Ipv4NetworkConfigurator;
import inet.node.ethernet.Eth100M;
import inet.node.tsn.TsnDevice;
import inet.node.tsn.TsnSwitch;
import rodas.applications.automotive.vehicle.BrakeProcessor;
import rodas.applications.automotive.vehicle.BrakeCommandSink;
import rodas.applications.automotive.vehicle.VehicleCommandAdapter;
import rodas.examples.automotive.connected.ConnectedVehicle;
import rodas.examples.automotive.platform.BrakeCanReceiver;
import rodas.examples.automotive.acf.AcfNode;
import rodas.node.can.CanNode;
import rodas.physicallayer.wired.can.CanBus;

// A warning received by the rear car triggers an authenticated snapshot.
// Both camera flows share the zone uplink with the tunneled CAN FD data.
network VehicleZones extends ConnectedVehicle
{
    parameters:
        @display("bgb=920,740,#f4f7fa,#b8c5d0,1");
        **.authenticated = true;
        **.protectedSnapshot = false;
    submodules:
        generate: BrakeProcessor { @display("p=100,335"); }
        source: CanNode { @display("p=100,460"); }
        first: CanBus { @display("p=215,460"); }
        talker: AcfNode {
            address = "02:00:00:00:00:01";
            peer = "02:00:00:00:00:02";
            gateway.direction = "talker";
            @display("p=335,460");
        }
        zone: TsnSwitch { @display("p=335,565"); }
        backbone: TsnSwitch { @display("p=555,565"); }
        listener: AcfNode {
            address = "02:00:00:00:00:02";
            peer = "02:00:00:00:00:01";
            gateway.direction = "listener";
            @display("p=555,460");
        }
        second: CanBus { @display("p=685,460"); }
        monitor: CanNode { @display("p=685,565"); }
        receiver: BrakeCanReceiver { @display("p=810,460"); }
        strip: VehicleCommandAdapter {
            commandBytes = 12B;
            @display("p=810,370");
        }
        verify: BrakeProcessor { @display("p=685,285"); }
        sink: BrakeCommandSink {
            processorModule = "^.verify";
            transport = "ACF";
            @display("p=810,285");
        }
        camera: TsnDevice { @display("p=225,660"); }
        burst: TsnDevice { @display("p=410,660"); }
        client: TsnDevice { @display("p=555,660"); }
        configurator: Ipv4NetworkConfigurator { @display("p=90,660"); }
    connections:
        source.cang[0] <--> first.port++;
        first.port++ <--> talker.bus;
        zone.ethg++ <--> Eth100M <--> backbone.ethg++;
        talker.ethernet <--> Eth100M <--> zone.ethg++;
        camera.ethg++ <--> Eth100M <--> zone.ethg++;
        burst.ethg++ <--> Eth100M <--> zone.ethg++;
        backbone.ethg++ <--> Eth100M <--> client.ethg++;
        backbone.ethg++ <--> Eth100M <--> listener.ethernet;
        listener.bus <--> second.port++;
        second.port++ <--> receiver.canBus;
        second.port++ <--> monitor.cang[0];
        receiver.out --> strip.in;
        strip.out++ --> sink.in;
}
