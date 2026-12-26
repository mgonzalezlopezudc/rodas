//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.applications.flexray;

import inet.common.SimpleModule;
import rodas.linklayer.flexray.contract.IFlexRayHost;

//
// Drives one FlexRay controller from a host application.
//
// The host selects wakeup channels, asks ~FlexRayController to run and writes
// values into static or dynamic transmit buffers using ~FlexRayReq. On
// reception it checks the delivered frame and its ~FlexRayInd metadata.
//
// Choose one way to generate traffic. Use `staticSlot` and `dynamicSlot` for
// simple periodic writes. For several streams, use the XML stream entries in
// `traffic` and `reception`. Each stream can send periodically or at chosen
// times, encode a counter or a message identity, and process received copies
// independently or keep the latest value.
//
// @see ~IFlexRayHost, ~FlexRayNode, ~FlexRayController, ~FlexRayClusterConfiguration, ~FlexRayEventRecorder
//
simple FlexRayDemoApp extends SimpleModule like IFlexRayHost
{
    parameters:
        string configurationModule = default(parent.configurationPath); // Path to the shared ~FlexRayClusterConfiguration module.
        string nodeName = default(parent.nodeName); // Node name matching a `<node>` entry in the cluster schedule.
        xml traffic = default(xml("<traffic/>")); // XML `<traffic>` document containing `<stream>` elements for periodic or sporadic transmission.
        xml reception = default(xml("<reception/>")); // XML `<reception>` document containing `<stream>` elements with `identified` payloads and `independent` or `latestValue` receptionPolicy.
        string channels @enum("A", "B", "AB") = default(parent.hasChannelA ? (parent.hasChannelB ? "AB" : "A") : "B"); // Attached FlexRay channels for this host (`"A"`, `"B"`, or `"AB"`).
        string wakeupChannels @enum("", "A", "B", "AB", "BA") = default(""); // Ordered attached channels on which to initiate wakeup before entering run mode (`""` skips active wakeup).
        bool initiallyAwake = default(parent.initiallyAwake); // Whether attached channel bus drivers start awake (`true`) or asleep awaiting remote wakeup (`false`).
        bool coldstarter = default(false); // Whether to issue `FLEXRAY_ALLOW_COLDSTART` so this node may lead cluster startup.
        double runAt @unit(s); // Earliest simulation time at which the application issues `FLEXRAY_RUN`.
        int staticSlot = default(0); // Legacy periodic static transmit slot ID (`0` disables legacy static writes; cannot be combined with `traffic`).
        string staticChannels @enum("A", "B", "AB") = default("A"); // Target channels for legacy static buffer writes (`"A"`, `"B"`, or `"AB"`).
        double staticWriteInterval @unit(s) = default(5ms); // Legacy periodic write interval for `staticSlot`.
        int dynamicSlot = default(0); // Legacy periodic dynamic transmit slot ID (`0` disables legacy dynamic writes; cannot be combined with `traffic`).
        string dynamicChannels @enum("A", "B", "AB") = default("A"); // Target channels for legacy dynamic buffer writes (`"A"`, `"B"`, or `"AB"`).
        int dynamicCycleRepetition = default(8); // Cycle repetition period used for legacy dynamic buffer writes.
        double dynamicWriteInterval @unit(s) = default(40ms); // Legacy periodic write interval for `dynamicSlot`.
        @class(::inet::flexray::FlexRayDemoApp);
        @display("i=rodas/flexray_app");
        @signal[runIssued](type=long);
        @signal[remoteWakeupChannel](type=long);
        @signal[wakeupCompletedChannel](type=long);
        @signal[receivedOnA](type=long);
        @signal[receivedOnB](type=long);
        @signal[applicationEvent](type=inet::flexray::FlexRayApplicationEvent);
        @statistic[runIssued](record=vector);
        @statistic[remoteWakeupChannel](record=vector);
        @statistic[wakeupCompletedChannel](record=vector);
        @statistic[receivedOnA](record=count,vector);
        @statistic[receivedOnB](record=count,vector);
    gates:
        input flexrayIn; // Receives decoded frame payloads (~FlexRayInd) and controller status indications (~FlexRayStatusInd).
        output flexrayOut; // Sends host transmit buffer writes (~FlexRayReq) and controller commands (~FlexRayCommandReq).
}
