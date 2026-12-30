//
// Copyright (C) 2026 OpenSim Ltd.
//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.linklayer.can.mac;

import inet.linklayer.base.MacProtocolBase;
import rodas.linklayer.can.contract.ICanMac;

//
// Controls when one CAN interface can transmit and which frames reach its
// applications.
//
// The controller takes a candidate from the transmit queue, builds a
// ~CanFrameHeader from ~CanReq and bids through ~CanPhy. A lost bid makes it
// wait for the next opportunity. With `reselectOnRetry` it can choose a
// different waiting frame. After a transmission error, `oneShotMode` and
// `retransmissionLimit` determine whether to retry.
//
// For an incoming frame, the acceptance filter controls delivery to the
// application. An accepted frame gets a ~CanInd tag and goes up immediately or
// through a bounded receive queue. Use `rxBufferCapacity`, `rxDrainInterval`
// and `rxOverflowPolicy` to model a slow reader.
//
// The transmit and receive error counters (TEC and REC) determine whether a
// node is error active, error passive or bus-off (ISO 11898-1:2024, 8.1.4). A
// passive transmitter observes an additional eight bit times of suspension. A
// bus-off controller stops participating. With `automaticBusOffRestart` it can
// recover after 128 groups of eleven recessive bits.
//
// Choose `controllerCapability` for Classical CAN, CAN FD or CAN XL. Use
// `loopbackMode` to observe local transmissions. The parameters
// `listenOnlyMode`, `restrictedOperation` and `errorSignalling` determine which
// signals a controller may drive on the bus.
//
// @see ~ICanMac, ~CanInterface, ~CanPhy, ~CanBus, ~CanFrameHeader, ~CanReq, ~CanInd, ~CanErrorInd
//
simple CanMac extends MacProtocolBase like ICanMac
{
    parameters:
        @class(CanMac);
        string timestampClockModule = default(""); // Optional INET clock for successful TX and accepted RX
        @signal[canTxTimestamp](type=simtime_t);
        @signal[canIndicationTimestamp](type=simtime_t);
        @statistic[canIndicationTimestamp](record=vector?; unit=s; interpolationmode=none);
        @signal[canReceiveResidenceTime](type=simtime_t);
        @statistic[canReceiveResidenceTime](record=vector?; unit=s; interpolationmode=none);
        @signal[canRxTimestamp](type=simtime_t);
        @statistic[canTxTimestamp](record=vector?; unit=s; interpolationmode=none);
        @statistic[canRxTimestamp](record=vector?; unit=s; interpolationmode=none);
        @display("i=rodas/can_mac");
        double bitrate @unit(bps) = default(500kbps); // nominal CAN arbitration bit rate advertised on NetworkInterface
        string acceptanceFilter = default(""); // comma-separated "id/mask" (or "id/mask@vcid/mask:af/mask" for XL); empty accepts all frames
        bool oneShotMode = default(false); // Disable retries after a transmission error. A frame that loses arbitration can still bid again.
        int retransmissionLimit = default(-1); // maximum error-induced retransmission attempts before dropping (-1 permits unlimited retries)
        bool reselectOnRetry = default(true); // re-evaluate the transmit queue head on retry so higher-priority frames can preempt
        string loopbackMode @enum("none","internal","external") = default("none"); // loopback mode ("none", "internal" without bus TX, or "external" with bus TX)
        string controllerCapability @enum("canClassic","canFdTolerant","canFd","canXl") = default("canXl"); // supported CAN protocol level ("canClassic", "canFdTolerant", "canFd", or "canXl")
        bool startSleeping = default(false); // begin physically asleep until local wake or matching CAN activity
        double wakeupDelay @unit(s) = default(0s); // delay from wake event to controller readiness
        int wakeupCanId = default(-1); // ideal wake identifier, -1 accepts all traffic
        int wakeupCanMask = default(0x1fffffff); // identifier mask for ideal wake filter
        @signal[canControllerSleeping](type=bool);
        @signal[canControllerReady](type=bool);
        @statistic[canControllerSleeping](record=vector?; interpolationmode=sample-hold);
        @statistic[canControllerReady](record=vector?; interpolationmode=sample-hold);
        bool listenOnlyMode = default(false); // monitor the bus without transmitting, driving ACK, or emitting active error flags
        bool restrictedOperation = default(false); // receive and drive ACK while inhibiting error and overload frame signalling
        bool errorSignalling = default(true); // enable error signalling (may be set to false only when controllerCapability is "canXl")
        bool protocolExceptionHandling = default(true); // enter 11-bit recessive re-integration on FD res or XL resXL instead of raising a form error
        bool automaticBusOffRestart = default(true); // request 128x11-bit recessive bus-off recovery immediately upon entering CAN_BUS_OFF
        int rxBufferCapacity = default(0); // bounded receive FIFO capacity in frames (0 disables buffering for immediate delivery)
        double rxDrainInterval @unit(s) = default(0s); // host read delay between draining consecutive buffered receive frames
        string rxOverflowPolicy @enum("dropNewest","overwriteOldest") = default("dropNewest"); // RX FIFO overflow policy ("dropNewest" or "overwriteOldest")
        @signal[packetSentToLower](type=inet::Packet); // emitted with each CAN frame sent to CanPhy
        @signal[packetReceivedFromLower](type=inet::Packet); // emitted with each CAN frame received from CanPhy
        @signal[packetSentToUpper](type=inet::Packet); // emitted with each accepted CAN frame sent to upper layers
        @signal[packetDropped](type=inet::Packet); // emitted with each dropped packet and its drop details
        @signal[canFrameDropped](type=inet::Packet); // emitted when a TX frame is dropped due to invalid format, capability, or retry limit
        @signal[canTxAborted](type=inet::Packet); // emitted when a transmission aborts before receiving ACK
        @signal[canRxBufferOverflow](type=inet::Packet); // emitted with the discarded packet when the bounded RX FIFO overflows
        @signal[canArbitrationLost](type=long); // emitted (value 1) when an arbitration bid loses to a higher-priority ID
        @signal[canArbitrationAttempt](type=long); // emitted (value 1) whenever an arbitration bid is submitted
        @signal[canArbitrationWon](type=long); // emitted (value 1) when an arbitration bid wins access to the bus
        @signal[canTxDelay](type=simtime_t); // Time from the recorded transmission attempt to confirmation. With queue reselection, a lost initial bid leaves the waiting time in the queue.
        @signal[canRetransmissions](type=long); // emitted (value 1) on each retransmission attempt
        @signal[canTransmissionConfirmed](type=long); // Packet tree ID after ACK or successful internal loopback.
        @signal[canPayloadBytesSent](type=long); // emitted with payload byte length on each acknowledged transmission
        @signal[canErrorStateChanged](type=long); // emitted with the new CanErrorState value on fault-confinement transitions
        @signal[canTecChanged](type=long); // emitted with the updated Transmit Error Counter (TEC)
        @signal[canRecChanged](type=long); // emitted with the updated Receive Error Counter (REC)
        @statistic[packetSentToLower](title="CAN frames sent"; record=count,"sum(packetBytes)"; interpolationmode=none); // count and total bytes of CAN frames sent to lower layer
        @statistic[packetReceivedFromLower](title="CAN frames received"; record=count,"sum(packetBytes)"; interpolationmode=none); // count and total bytes of CAN frames received from lower layer
        @statistic[canFrameDropped](title="CAN frames dropped"; record=count; interpolationmode=none); // total count of dropped CAN frames
        @statistic[canTxAborted](title="CAN TX aborts"; record=count; interpolationmode=none); // total count of aborted CAN transmissions
        @statistic[canRxBufferOverflow](title="CAN RX buffer overflows"; record=count; interpolationmode=none); // total count of RX FIFO overflow events
        @statistic[canArbitrationLost](title="CAN arbitration losses"; record=count; interpolationmode=none); // total count of lost arbitration bids
        @statistic[canArbitrationAttempt](title="CAN arbitration attempts"; record=count; interpolationmode=none); // total count of arbitration bid attempts
        @statistic[canArbitrationWon](title="CAN arbitration wins"; record=count; interpolationmode=none); // total count of won arbitration bids
        @statistic[canTransmissionConfirmed](record=vector?; interpolationmode=none); // optionally record confirmed packet tree IDs
        @statistic[canTxDelay](title="CAN TX delay"; record=mean,max,histogram,vector; unit=s; interpolationmode=none); // Delay recorded by the MAC on success. Inspect queueingTime on the queue for the wait before dequeue.
        @statistic[canRetransmissions](title="CAN retransmissions"; record=count; interpolationmode=none); // total count of CAN frame retransmissions
        @statistic[canPayloadBytesSent](title="CAN effective payload bytes sent"; record=sum; unit=B; interpolationmode=none); // cumulative effective payload bytes transmitted successfully
        @statistic[canErrorState](title="CAN error state"; source=canErrorStateChanged; record=vector; interpolationmode=sample-hold); // sample-hold vector of controller CanErrorState
        @statistic[canTec](title="CAN TEC"; source=canTecChanged; record=vector; interpolationmode=sample-hold); // sample-hold vector of Transmit Error Counter (TEC)
        @statistic[canRec](title="CAN REC"; source=canRecChanged; record=vector; interpolationmode=sample-hold); // sample-hold vector of Receive Error Counter (REC)
}
