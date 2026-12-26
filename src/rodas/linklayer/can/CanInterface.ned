//
// Copyright (C) 2026 OpenSim Ltd.
//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.linklayer.can;

import rodas.linklayer.can.contract.ICanInterface;
import rodas.linklayer.can.contract.ICanMac;
import inet.networklayer.common.NetworkInterface;
import rodas.physicallayer.wired.can.ICanPhy;
import inet.queueing.contract.IPacketQueue;
import inet.queueing.contract.ITrafficConditioner;

//
// Connects a node's applications to one CAN bus.
//
// Outgoing packets enter at `upperLayerIn`, pass through the optional
// `egressTC` traffic conditioner and wait in `queue`. By default ~PacketQueue
// uses `CanIdPacketComparator` to select by arbitration priority. A
// higher-priority arrival can move ahead of waiting frames. It cannot interrupt
// a frame already on the bus. Choose ~CanLatestValueQueue to replace an older
// waiting sample with its newest value.
//
// The `mac` controller competes for access through the `phy` transceiver. In
// the reverse direction, accepted frames pass through the optional `ingressTC`
// conditioner to `upperLayerOut`.
//
// @see ~ICanInterface, ~CanMac, ~CanPhy, ~CanLatestValueQueue, ~CanNode
//
module CanInterface extends NetworkInterface like ICanInterface
{
    parameters:
        string interfaceTableModule; // path to the host node's InterfaceTable module
        string protocol = default("can"); // link-layer protocol identifier registered for this interface
        double bitrate @unit(bps) = default(500kbps); // nominal CAN bus bit rate propagated as the default to mac and phy
        *.interfaceTableModule = default(absPath(this.interfaceTableModule));
        mac.bitrate = default(this.bitrate);
        phy.nominalBitrate = default(this.bitrate);
        @display("bgb=745,425,#f4f7fa,#b8c5d0,1;i=rodas/can_interface");
    gates:
        input upperLayerIn; // input gate for outgoing packets from upper layers or dispatchers
        output upperLayerOut; // output gate delivering accepted incoming CAN frames to upper layers
        inout phys; // bidirectional physical connection to the shared CAN bus (ICanBus)
    submodules:
        egressTC: <default("")> like ITrafficConditioner if typename != "" {
            @display("p=465,65");
        }
        ingressTC: <default("")> like ITrafficConditioner if typename != "" {
            @display("p=675,150");
        }
        queue: <default("PacketQueue")> like IPacketQueue {
            parameters:
                comparatorClass = default("inet::can::CanIdPacketComparator");
                packetCapacity = default(1000);
                @display("p=315,150");
        }
        mac: <default("CanMac")> like ICanMac {
            @display("p=525,250");
        }
        phy: <default("CanPhy")> like ICanPhy {
            @display("p=395,350");
        }
    connections:
        upperLayerIn --> { @display("m=n"); } --> egressTC.in if exists(egressTC);
        egressTC.out --> queue.in if exists(egressTC);
        upperLayerIn --> { @display("m=n"); } --> queue.in if !exists(egressTC);

        queue.out --> mac.upperLayerIn;
        mac.lowerLayerOut --> phy.upperLayerIn;
        phy.upperLayerOut --> mac.lowerLayerIn;
        phy.phys <--> { @display("m=e"); } <--> phys;

        mac.upperLayerOut --> ingressTC.in if exists(ingressTC);
        ingressTC.out --> { @display("m=n"); } --> upperLayerOut if exists(ingressTC);
        mac.upperLayerOut --> { @display("m=n"); } --> upperLayerOut if !exists(ingressTC);
}
