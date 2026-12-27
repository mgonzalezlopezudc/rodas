// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.acf;

import inet.applications.ethernet.EthernetSocketIo;
import inet.common.MessageDispatcher;
import inet.common.packet.recorder.PcapRecorder;
import inet.common.scenario.ScenarioManager;
import inet.linklayer.ethernet.basic.EthernetEncapsulation;
import inet.linklayer.ethernet.basic.EthernetInterface;
import inet.networklayer.common.InterfaceTable;
import inet.node.base.NodeBase;
import inet.node.ethernet.Eth100M;
import inet.node.tsn.TsnSwitch;
import rodas.applications.automotive.gateway.AcfCanGateway;
import rodas.linklayer.can.CanInterface;
import rodas.node.can.CanNode;
import rodas.physicallayer.wired.can.CanBus;

module AcfNode extends NodeBase
{
    parameters:
        string address;
        string peer;
        *.interfaceTableModule = default(absPath(".interfaceTable"));
        @display("i=rodas/automotive_gateway");
        @statistic[confirmed](source=can.mac.canTransmissionConfirmed; record=count,vector);
        @statistic[ingress](source=packetBytes(can.mac.packetSentToUpper); record=vector);
        @statistic[ethernetStart](source=eth.mac.transmissionStarted; record=vector(count));
    gates:
        inout bus;
        inout ethernet;
    submodules:
        interfaceTable: InterfaceTable { @display("p=80,60"); }
        gateway: AcfCanGateway { @display("p=240,60"); }
        canDispatcher: MessageDispatcher { @display("p=140,180"); }
        can: CanInterface { @display("p=140,320"); }
        socket: EthernetSocketIo {
            interface = "eth";
            localAddress = parent.address;
            remoteAddress = parent.peer;
            protocol = "tsn";
            steal = true;
            @display("p=340,120");
        }
        dispatcher: MessageDispatcher { @display("p=340,180"); }
        encapsulation: EthernetEncapsulation {
            registerProtocol = true;
            @display("p=340,250");
        }
        eth: EthernetInterface {
            address = parent.address;
            @display("p=340,320");
        }
        capture: PcapRecorder {
            moduleNamePatterns = "eth";
            fileFormat = "pcap";
            @display("p=450,320");
        }
    connections:
        gateway.canOut --> canDispatcher.in++;
        canDispatcher.out++ --> gateway.canIn;
        canDispatcher.out++ --> can.upperLayerIn;
        can.upperLayerOut --> canDispatcher.in++;
        bus <--> can.phys;
        gateway.ethernetOut --> socket.trafficIn;
        socket.trafficOut --> gateway.ethernetIn;
        socket.socketOut --> dispatcher.in++;
        dispatcher.out++ --> socket.socketIn;
        dispatcher.out++ --> encapsulation.upperLayerIn;
        encapsulation.upperLayerOut --> dispatcher.in++;
        encapsulation.lowerLayerOut --> eth.upperLayerIn;
        eth.upperLayerOut --> encapsulation.lowerLayerIn;
        ethernet <--> eth.phys;
}

network AcfNetwork
{
    parameters:
        bool switched = default(false);
        bool competing = default(false);
        @display("bgb=920,360");
    submodules:
        scenarioManager: ScenarioManager { @display("p=70,65"); }
        source: CanNode { @display("p=60,180"); }
        first: CanBus { @display("p=165,180"); }
        talker: AcfNode {
            address = "02:00:00:00:00:01";
            peer = "02:00:00:00:00:02";
            gateway.direction = default("talker");
            @display("p=275,180");
        }
        zone: TsnSwitch if switched { @display("p=400,180"); }
        backbone: TsnSwitch if switched { @display("p=520,180"); }
        listener: AcfNode {
            address = "02:00:00:00:00:02";
            peer = "02:00:00:00:00:01";
            gateway.direction = default("listener");
            @display("p=640,180");
        }
        second: CanBus { @display("p=750,180"); }
        rival: CanNode if competing { @display("p=750,290"); }
        target: CanNode { @display("p=855,180"); }
    connections:
        source.cang[0] <--> first.port++;
        talker.bus <--> first.port++;
        talker.ethernet <--> Eth100M <--> listener.ethernet if !switched;
        talker.ethernet <--> Eth100M <--> zone.ethg++ if switched;
        zone.ethg++ <--> Eth100M <--> backbone.ethg++ if switched;
        backbone.ethg++ <--> Eth100M <--> listener.ethernet if switched;
        listener.bus <--> second.port++;
        rival.cang[0] <--> second.port++ if competing;
        target.cang[0] <--> second.port++;
}
