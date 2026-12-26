//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.linklayer.flexray;

import inet.common.SimpleModule;

//
// Runs the FlexRay schedule for one node and controls one or two ~FlexRayPhy
// modules.
//
// The host issues ~FlexRayCommandReq commands for configuration, wakeup and
// startup. The controller can initiate a schedule with other startup nodes or
// join one already running. Its protocol operation control (POC) state machine
// manages these transitions.
//
// The host writes a value with ~FlexRayReq. At slot assembly the controller
// takes a snapshot of the buffer. A later write must wait for another
// opportunity. Static slots have fixed times. Dynamic slots advance separately
// on each channel according to the traffic there. A received frame reaches the
// host with a ~FlexRayInd tag.
//
// The controller uses an ~OscillatorBasedClock with a nominal 25 ns tick. It
// compares synchronization frame arrivals with the schedule and combines the
// measurements using a fault-tolerant midpoint to correct offset and rate.
//
// @see ~FlexRayInterface, ~FlexRayClusterConfiguration, ~FlexRayPhy, ~IFlexRayHost, ~FlexRayReq, ~FlexRayInd, ~FlexRayCommandReq, ~FlexRayStatusInd
//
simple FlexRayController extends SimpleModule
{
    parameters:
        string configurationModule; // Path to the shared ~FlexRayClusterConfiguration module.
        string nodeName; // Node name matching a `<node>` entry in the cluster schedule.
        string clockModule; // Path to the node's ~OscillatorBasedClock module (requires future event set scheduling and a 25 ns ~ConstantDriftOscillator).
        bool initiallyAwake; // Whether attached channel bus drivers start awake (`true`) or asleep awaiting wakeup (`false`).
        @class(flexray::FlexRayController);
        @display("i=rodas/flexray_controller");
        @signal[cycleStarted](type=long);
        @signal[staticSlotStarted](type=long);
        @signal[frameAssembled](type=inet::Packet);
        @signal[frameRejected](type=string);
        @signal[hostWriteRejected](type=string);
        @signal[bufferEvent](type=inet::flexray::FlexRayBufferEvent);
        @signal[frameSent](type=inet::Packet);
        @signal[dynamicSlotA](type=long);
        @signal[dynamicSlotB](type=long);
        @signal[dynamicOverrun](type=long);
        @signal[symbolWindowStarted](type=long);
        @signal[networkIdleStarted](type=long);
        @signal[controllerState](type=long);
        @signal[syncMeasured](type=long);
        @signal[startupIdentityEligible](type=long); // Startup identity retained for this cycle and channel.
        @signal[syncOverflow](type=long);
        @signal[offsetCorrection](type=long);
        @signal[offsetCorrectionStatus](type=long);
        @signal[rateCorrection](type=long);
        @signal[rateCorrectionStatus](type=long);
        @signal[wakeupResult](type=long);
        @signal[hostCommandRejected](type=string);
        @signal[casSent](type=long);
        @signal[coldstartAttempts](type=long);
        @signal[startupChannel](type=long);
        @signal[startupGrid](type=long);
        @signal[startupAborted](type=long);
        @statistic[cycleStarted](record=vector);
        @statistic[controllerState](record=vector);
        @statistic[dynamicSlotA](record=vector);
        @statistic[dynamicSlotB](record=vector);
        @statistic[offsetCorrection](record=vector?);
        @statistic[offsetCorrectionStatus](record=vector?);
        @statistic[rateCorrection](record=vector?);
        @statistic[rateCorrectionStatus](record=vector?);
        @statistic[syncMeasured](record=vector?);
        @statistic[staticSlotStarted](record=vector?);
    gates:
        input hostIn; // Receives host transmit buffer writes (~FlexRayReq) and control commands (~FlexRayCommandReq).
        output hostOut; // Sends decoded received payloads (~FlexRayInd) and controller status indications (~FlexRayStatusInd).
        input phyIn[2]; // Receives physical-layer event indications from the attached ~FlexRayPhy modules (`[0]` for Channel A, `[1]` for Channel B).
        output phyOut[2]; // Sends transmission and driver control commands to the attached ~FlexRayPhy modules (`[0]` for Channel A, `[1]` for Channel B).
}
