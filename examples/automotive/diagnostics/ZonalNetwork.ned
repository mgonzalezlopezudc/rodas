// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.diagnostics;

import inet.networklayer.configurator.ipv4.Ipv4NetworkConfigurator;
import inet.node.ethernet.Eth100M;
import inet.node.tsn.TsnDevice;
import inet.node.tsn.TsnSwitch;
import inet.common.scenario.ScenarioManager;
import rodas.node.can.CanNode;
import rodas.physicallayer.wired.can.CanBus;

import inet.applications.contract.IApp;
import rodas.applications.automotive.gateway.AutomotiveEcu;
import rodas.applications.someip.CommandEndpoint;
import rodas.linklayer.lin.LinBus;
import rodas.linklayer.lin.LinNode;

// Foreground brake commands and completed LIN frames compete for one CPU.
module EdgeController like IApp
{
    parameters:
        bool canBus;
    gates:
        input socketIn;
        input localIn @directIn;
        output socketOut;
    submodules:
        cpu: AutomotiveEcu;
        endpoint: CommandEndpoint {
            canBus = parent.canBus;
        }
    connections:
        localIn --> cpu.in;
        cpu.out --> endpoint.localIn;
        socketIn --> endpoint.socketIn;
        socketOut <-- endpoint.socketOut;
}

network ZonalNetwork
{
    parameters:
        bool bodyBus = default(false);
        bool redundant = default(false);
        bool secondClient = default(false);
        bool canBus = default(false);
        bool diagnostics = default(false);
        bool diagnosticIp = default(this.diagnostics);
        bool diagnosticCan = default(this.diagnostics);
        @display("bgb=920,520");
    submodules:
        configurator: Ipv4NetworkConfigurator { @display("p=80,45"); }
        scenarioManager: ScenarioManager if redundant { @display("p=240,45"); }
        server: TsnDevice { @display("p=80,155"); }
        camera: TsnDevice { @display("p=80,245"); }
        radar: TsnDevice { @display("p=80,335"); }
        zone: TsnSwitch { @display("p=315,245"); }
        backbone: TsnSwitch { @display("p=575,245"); }
        client: TsnDevice { @display("p=825,155"); }
        standby: TsnDevice if secondClient { @display("p=825,245"); }
        actuator: TsnDevice { @display("p=315,125"); }
        tester: TsnDevice if diagnosticIp { @display("p=825,335"); }
        gateway: TsnDevice if diagnosticIp { @display("p=315,350"); }
        adapter: CanNode if diagnosticCan { @display("p=315,440"); }
        ecu: CanNode if diagnosticCan { @display("p=510,440"); }
        lin: LinBus if bodyBus {
            frameIds = [0x12];
            dataLengths = [4];
            @display("p=650,250");
        }
        door: LinNode if bodyBus {
            frameId = 0x12;
            data = [1, 2, 3, 4];
            @display("p=650,340");
        }
        bus: CanBus if canBus { @display("p=650,440"); }
        control: CanNode if canBus { @display("p=650,125"); }
        motor: CanNode if canBus { @display("p=825,440"); }
    connections:
        zone.ethg++ <--> Eth100M <--> backbone.ethg++;
        server.ethg++ <--> Eth100M <--> zone.ethg++;
        camera.ethg++ <--> Eth100M <--> zone.ethg++;
        radar.ethg++ <--> Eth100M <--> zone.ethg++;
        actuator.ethg++ <--> Eth100M <--> zone.ethg++;
        client.ethg++ <--> Eth100M <--> backbone.ethg++;
        standby.ethg++ <--> Eth100M <--> backbone.ethg++ if secondClient;
        zone.ethg++ <--> Eth100M <--> backbone.ethg++ if redundant;
        gateway.ethg++ <--> Eth100M <--> zone.ethg++ if diagnosticIp;
        tester.ethg++ <--> Eth100M <--> backbone.ethg++ if diagnosticIp;
        adapter.cang[0] <--> bus.port++ if diagnosticCan;
        ecu.cang[0] <--> bus.port++ if diagnosticCan;
        lin.port++ <--> door.bus if bodyBus;
        control.cang[0] <--> bus.port++ if canBus;
        motor.cang[0] <--> bus.port++ if canBus;
}
