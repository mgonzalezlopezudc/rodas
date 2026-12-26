//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.node.flexray;

import inet.clock.model.OscillatorBasedClock;
import inet.clock.oscillator.ConstantDriftOscillator;
import inet.common.MessageDispatcher;
import rodas.linklayer.flexray.FlexRayInterface;
import rodas.linklayer.flexray.contract.IFlexRayHost;
import inet.networklayer.common.InterfaceTable;
import inet.node.base.NodeBase;

//
// Models one electronic control unit (ECU) on a FlexRay network.
//
// The `host` application implements ~IFlexRayHost. A ~MessageDispatcher
// connects it to ~FlexRayInterface, which can use channel A, channel B or both.
// The interface appears in the node's ~InterfaceTable.
//
// Each ECU has its own ~OscillatorBasedClock. The ~ConstantDriftOscillator uses
// a nominal 25 ns tick. Give the nodes different oscillator drifts to see how
// their controllers keep the same schedule.
//
// @see ~FlexRayInterface, ~FlexRayController, ~FlexRayClusterConfiguration, ~IFlexRayHost, ~FlexRayDemoApp, ~OscillatorBasedClock, ~ConstantDriftOscillator
//
module FlexRayNode extends NodeBase
{
    parameters:
        string configurationModule; // Path (relative or absolute) to the shared ~FlexRayClusterConfiguration module.
        string configurationPath = absPath(configurationModule); // Resolved absolute path of `configurationModule` forwarded to submodules.
        string nodeName = default(fullName()); // Node identifier matching a `<node>` entry in the cluster schedule (defaults to `fullName()`).
        bool hasChannelA = default(true); // Enables attachment to FlexRay Channel A.
        bool hasChannelB = default(false); // Enables attachment to FlexRay Channel B.
        bool initiallyAwake = default(true); // Whether attached channel bus drivers start awake (`true`) or asleep awaiting remote wakeup (`false`).
        string localClockPath = absPath(".clock"); // Resolved absolute path to this node's `.clock` submodule.
        clock.typename = default("OscillatorBasedClock"); // Clock module type used for FlexRay microtick and cycle timing.
        clock.oscillator.typename = default("ConstantDriftOscillator"); // Oscillator type driving the local clock.
        clock.oscillator.nominalTickLength = default(25ns); // Nominal oscillator microtick duration required by the FlexRay controller and PHY.
        @display("bgb=-,-,#f4f7fa,#b8c5d0,1;i=rodas/flexray_node");
    gates:
        inout channelA; // Bidirectional physical wire interface for FlexRay Channel A (active when `hasChannelA` is `true`).
        inout channelB; // Bidirectional physical wire interface for FlexRay Channel B (active when `hasChannelB` is `true`).
    submodules:
        host: <default("")> like IFlexRayHost if typename != "" {
            @display("p=290,150");
        }
        interfaceTable: InterfaceTable {
            @display("p=125,240;is=s");
        }
        dispatcher: MessageDispatcher {
            interfaceTableModule = "^.interfaceTable";
            @display("p=530,245;b=170,10");
        }
        flexray: FlexRayInterface {
            configurationModule = parent.configurationPath;
            nodeName = parent.nodeName;
            clockModule = parent.localClockPath;
            hasChannelA = parent.hasChannelA;
            hasChannelB = parent.hasChannelB;
            initiallyAwake = parent.initiallyAwake;
            @display("p=595,420");
        }
    connections allowunconnected:
        host.flexrayOut --> dispatcher.in++ if exists(host);
        dispatcher.out++ --> host.flexrayIn if exists(host);
        dispatcher.out++ --> flexray.hostIn;
        flexray.hostOut --> dispatcher.in++ if exists(host);
        channelA <--> flexray.channelA if hasChannelA;
        channelB <--> flexray.channelB if hasChannelB;
}
