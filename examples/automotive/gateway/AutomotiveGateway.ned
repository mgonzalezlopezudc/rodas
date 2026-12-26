//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.examples.automotive.gateway;

import rodas.applications.automotive.gateway.CanGateway;
import rodas.applications.automotive.gateway.AutomotiveEcu;
import rodas.applications.automotive.gateway.GatewayPayloadVerifier;
import inet.applications.ethernet.EthernetSocketIo;
import inet.clock.model.OscillatorBasedClock;
import inet.clock.oscillator.ConstantDriftOscillator;
import inet.common.MessageDispatcher;
import rodas.linklayer.can.CanInterface;
import inet.linklayer.ethernet.basic.EthernetInterface;
import inet.linklayer.ethernet.basic.EthernetEncapsulation;
import rodas.linklayer.flexray.FlexRayClusterConfiguration;
import rodas.linklayer.flexray.FlexRayInterface;
import inet.networklayer.common.InterfaceTable;
import inet.node.base.NodeBase;
import rodas.node.can.CanNode;
import rodas.node.flexray.FlexRayNode;
import rodas.physicallayer.wired.can.CanBus;
import inet.physicallayer.wired.common.WireJunction;
import rodas.physicallayer.wired.flexray.FlexRayWire;
import rodas.physicallayer.wired.flexray.FlexRayActiveStar;

module GatewayNode extends NodeBase
{
    parameters:
        string configurationModule;
        string configurationPath = absPath(configurationModule);
        string nodeName = default(fullName());
        bool hasChannelA = default(true);
        bool hasChannelB = default(false);
        bool hasProcessor = default(false); // Insert a schedulable ECU before CAN forwarding
        bool initiallyAwake = default(true);
        clock.typename = "OscillatorBasedClock";
        clock.oscillator.typename = "ConstantDriftOscillator";
        clock.oscillator.nominalTickLength = 25ns;
        *.interfaceTableModule = default(absPath(".interfaceTable"));
        @display("bgb=-,-,#f4f7fa,#b8c5d0,1");
    gates:
        inout canBus;
        inout channelA;
        inout channelB;
        inout ethernet;
    submodules:
        interfaceTable: InterfaceTable {
            @display("p=125,240;is=s");
        }
        host: CanGateway {
            @display("p=500,100;is=l");
        }
        ecu: AutomotiveEcu if hasProcessor {
            @display("p=360,350;i=automotive/realistic/ecu");
        }
        canDispatcher: MessageDispatcher {
            @display("p=300,245;b=165,12");
        }
        flexDispatcher: MessageDispatcher {
            @display("p=700,245;b=165,12");
        }
        ethernetDispatcher: MessageDispatcher {
            @display("p=1035,245;b=210,14");
        }
        can: CanInterface {
            @display("p=235,445");
        }
        flexray: FlexRayInterface {
            configurationModule = parent.configurationPath;
            nodeName = parent.nodeName;
            clockModule = absPath("^.clock");
            hasChannelA = true;
            hasChannelB = parent.hasChannelB;
            initiallyAwake = parent.initiallyAwake;
            @display("p=350,525");
        }
        ethernetSocket: EthernetSocketIo {
            interface = "eth";
            remoteAddress = "FF:FF:FF:FF:FF:FF";
            @display("p=670,185");
        }
        encapsulation: EthernetEncapsulation {
            registerProtocol = true;
            @display("p=1120,365");
        }
        eth: EthernetInterface {
            @display("p=835,445");
        }
    connections allowunconnected:
        host.canOut --> canDispatcher.in++;
        canDispatcher.out++ --> host.canIn;
        canDispatcher.out++ --> can.upperLayerIn;
        can.upperLayerOut --> canDispatcher.in++ if !hasProcessor;
        can.upperLayerOut --> ecu.in if hasProcessor;
        ecu.out --> canDispatcher.in++ if hasProcessor;
        canBus <--> can.phys;
        host.flexrayOut --> flexDispatcher.in++;
        flexDispatcher.out++ --> host.flexrayIn;
        flexDispatcher.out++ --> flexray.hostIn;
        flexray.hostOut --> flexDispatcher.in++;
        channelA <--> flexray.channelA;
        channelB <--> flexray.channelB if hasChannelB;
        host.ethernetOut --> ethernetSocket.trafficIn;
        ethernetSocket.socketOut --> ethernetDispatcher.in++;
        ethernetDispatcher.out++ --> ethernetSocket.socketIn;
        ethernetDispatcher.out++ --> encapsulation.upperLayerIn;
        encapsulation.upperLayerOut --> ethernetDispatcher.in++;
        encapsulation.lowerLayerOut --> eth.upperLayerIn;
        eth.upperLayerOut --> encapsulation.lowerLayerIn;
        ethernet <--> eth.phys;
}

module GatewayEthernetReceiver extends NodeBase
{
    parameters:
        *.interfaceTableModule = default(absPath(".interfaceTable"));
        @display("bgb=-,-,#f4f7fa,#b8c5d0,1");
    gates:
        inout ethernet;
    submodules:
        interfaceTable: InterfaceTable {
            @display("p=125,240;is=s");
        }
        dispatcher: MessageDispatcher {
            @display("p=560,280;b=150,10");
        }
        socket: EthernetSocketIo {
            interface = "eth";
            localAddress = "FF:FF:FF:FF:FF:FF";
            protocol = "automotiveGatewayPayload";
            steal = true;
            @display("p=285,205");
        }
        sink: GatewayPayloadVerifier {
            @display("p=435,110");
        }
        encapsulation: EthernetEncapsulation {
            registerProtocol = true;
            @display("p=615,440");
        }
        eth: EthernetInterface {
            @display("p=335,525");
        }
    connections allowunconnected:
        socket.trafficOut --> sink.in;
        socket.socketOut --> dispatcher.in++;
        dispatcher.out++ --> socket.socketIn;
        dispatcher.out++ --> encapsulation.upperLayerIn;
        encapsulation.upperLayerOut --> dispatcher.in++;
        encapsulation.lowerLayerOut --> eth.upperLayerIn;
        eth.upperLayerOut --> encapsulation.lowerLayerIn;
        ethernet <--> eth.phys;
}

module GatewayScenario
{
    parameters:
        bool dualChannel = default(false); // Use two independently switchable active stars
        bool hasBackgroundTraffic = default(false);
        @display("bgb=790,470,#f4f7fa,#b8c5d0,1");
    submodules:
        configuration: FlexRayClusterConfiguration {
            @display("p=100,60");
        }
        bus: CanBus {
            @display("p=245,220");
        }
        source: CanNode {
            @display("p=90,165");
        }
        background: CanNode if hasBackgroundTraffic {
            @display("p=90,275");
        }
        gateway: GatewayNode {
            @display("p=390,220;i=automotive/realistic/gateway");
            configurationModule = "^.configuration";
            hasChannelB = parent.dualChannel;
        }
        peer[2]: FlexRayNode {
            configurationModule = "^.configuration";
            hasChannelB = parent.dualChannel;
            host.typename = default("rodas.applications.flexray.FlexRayDemoApp");
            @display("p=720,220,column,105");
        }
        tap[3]: WireJunction if !dualChannel {
            @display("p=550,220,column,85");
        }
        starA: FlexRayActiveStar if dualChannel {
            @display("p=550,80");
        }
        starB: FlexRayActiveStar if dualChannel {
            @display("p=550,360");
        }
        receiver: GatewayEthernetReceiver {
            @display("p=160,380;i=automotive/realistic/monitor");
        }
    connections allowunconnected:
        source.cang[0] <--> bus.port++;
        background.cang[0] <--> bus.port++ if hasBackgroundTraffic;
        gateway.canBus <--> bus.port++;
        gateway.channelA <--> FlexRayWire <--> tap[0].port++ if !dualChannel;
        gateway.channelA <--> FlexRayWire { delay = 75ns; } <--> starA.branch++ if dualChannel;
        gateway.channelB <--> FlexRayWire { delay = 75ns; } <--> starB.branch++ if dualChannel;
        for i=0..1 {
            peer[i].channelA <--> FlexRayWire <--> tap[i+1].port++ if !dualChannel;
            tap[i].port++ <--> FlexRayWire { delay = 125ns; } <--> tap[i+1].port++ if !dualChannel;
            peer[i].channelA <--> FlexRayWire { delay = 75ns; } <--> starA.branch++ if dualChannel;
            peer[i].channelB <--> FlexRayWire { delay = 75ns; } <--> starB.branch++ if dualChannel;
        }
        gateway.ethernet <--> { datarate = 100Mbps; delay = 1us; } <--> receiver.ethernet;
}

network AutomotiveGateway extends GatewayScenario
{
}
