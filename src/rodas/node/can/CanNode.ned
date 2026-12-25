//
// Copyright (C) 2026 OpenSim Ltd.
//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.node.can;

import inet.applications.contract.IApp;
import inet.common.MessageDispatcher;
import inet.common.packet.recorder.PcapRecorder;
import rodas.linklayer.can.contract.ICanInterface;
import inet.networklayer.common.InterfaceTable;
import inet.node.base.NodeBase;
import inet.protocolelement.contract.IProtocolLayer;

//
// Models an electronic control unit (ECU) with one or more CAN interfaces.
//
// Set `numApps` to choose the number of applications (default type ~CanApp) and
// `numCanInterfaces` to choose the number of interfaces (default type
// ~CanInterface). Each interface appears in the node's ~InterfaceTable.
//
// Follow a message from the application dispatcher `at` to the interface
// dispatcher `li`. They connect directly unless you set `isotp.typename` to a
// transport such as ~IsoTp. The transport can split a long message into frames
// for the bus.
//
// Optional ~PcapRecorder modules use `CanSocketCanPcapRecorderHelper` to record
// frames as SocketCAN captures (link type 227).
//
// @see ~CanInterface, ~CanApp, ~IsoTp, ~CanBus
//
module CanNode extends NodeBase
{
    parameters:
        bool recordPcap = default(false); // enable SocketCAN PCAP packet capture on CAN interfaces
        int numPcapRecorders = default(recordPcap ? 1 : 0); // number of PcapRecorder submodules (defaults to 1 when recordPcap is true)
        int numApps = default(0); // number of application submodules instantiated in app[]
        int numCanInterfaces = default(1); // number of CAN interfaces and external cang[] bus gates
        pcapRecorder[*].pcapFile = default("${resultdir}/${configname}-#${runnumber}" + fullPath() + ".pcap");
        pcapRecorder[*].fileFormat = default("pcap");
        pcapRecorder[*].moduleNamePatterns = default("can[*]");
        pcapRecorder[*].sendingSignalNames = default("packetSentToLower");
        pcapRecorder[*].receivingSignalNames = default("packetReceivedFromLower");
        pcapRecorder[*].dumpProtocols = default("can");
        pcapRecorder[*].helpers = default("inet::can::CanSocketCanPcapRecorderHelper");
        *.interfaceTableModule = default(absPath(".interfaceTable"));
        @display("bgb=-,-,#f4f7fa,#b8c5d0,1;i=device/card");
    gates:
        inout cang[numCanInterfaces] @allowUnconnected; // bidirectional physical CAN bus gates wired to each can[] interface
    submodules:
        interfaceTable: InterfaceTable {
            @display("p=125,240;is=s");
        }
        pcapRecorder[numPcapRecorders]: PcapRecorder {
            @display("p=135,720;is=s");
        }
        app[numApps]: <default("CanApp")> like IApp {
            @display("p=290,230,column,100");
        }
        at: MessageDispatcher {
            @display("p=405,330;b=6,300");
        }
        isotp: <default("")> like IProtocolLayer if typename != "" {
            @display("p=520,230");
        }
        li: MessageDispatcher {
            @display("p=635,330;b=6,300");
        }
        can[sizeof(cang)]: <default("CanInterface")> like ICanInterface {
            @display("p=750,230,column,100");
        }
    connections allowunconnected:
        for i=0..numApps-1 {
            app[i].socketOut --> at.in++;
            app[i].socketIn <-- at.out++;
        }
        at.out++ --> li.in++ if !exists(isotp);
        li.out++ --> at.in++ if !exists(isotp);
        at.out++ --> isotp.upperLayerIn if exists(isotp);
        isotp.upperLayerOut --> at.in++ if exists(isotp);
        isotp.lowerLayerOut --> li.in++ if exists(isotp);
        li.out++ --> isotp.lowerLayerIn if exists(isotp);
        for i=0..sizeof(cang)-1 {
            li.out++ --> can[i].upperLayerIn;
            can[i].upperLayerOut --> li.in++;
            cang[i] <--> can[i].phys;
        }
}
