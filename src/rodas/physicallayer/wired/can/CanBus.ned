//
// Copyright (C) 2026 OpenSim Ltd.
//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.physicallayer.wired.can;

import inet.common.SimpleModule;

//
// Arbitrates simultaneous transmissions and delivers frames to the CAN
// transceivers on a shared bus.
//
// The bus gathers ~CanSignal bids during `arbitrationWindow`. It compares the
// arbitration bits as the nodes would observe them on a wire where a dominant
// zero overrides a one. If the bids tie, the data can still differ and cause a
// collision. The bus combines acknowledgement pulses and error flags from
// multiple nodes. It schedules frame events without scheduling an event for
// every bit.
//
// After a frame, the bus accounts for the three-bit intermission and up to two
// successive overload frames. It reports groups of eleven recessive bits for
// controllers recovering from bus-off or a protocol exception.
//
// To examine timing, enable propagation checks (`enablePropagationDelay`),
// receiver sampling on the time-quantum grid (`enableNominalSampling`),
// acknowledgement timing at the sender (`enableAckTiming`) or the
// acknowledgement and end-of-frame checks at each receiver
// (`enableReceiverTrailerSampling`).
//
// @see ~ICanBus, ~CanPhy, ~CanMac, ~CanSignal
//
simple CanBus extends SimpleModule like ICanBus
{
    parameters:
        @class(CanBus);
        @display("i=rodas/can_bus");
        double arbitrationWindow @unit(s) = default(0s); // coincidence window for simultaneous arbitration bids (<= half nominal bit time)
        double nominalBitrate @unit(bps) = default(500kbps); // bus-wide nominal bit rate used for arbitration, IFS, error/overload timing, and occupancy
        bool enablePropagationDelay = default(false); // enable analytical propagation-segment budget checks and propagation-delayed ACK/delivery timing
        bool enableNominalSampling = default(false); // enable quantum-grid waveform sampling at compatible receivers across nominal and data phases
        bool enableAckTiming = default(false); // sample propagated receiver ACK pulses on each transmitter's nominal bit clock
        bool enableReceiverTrailerSampling = default(false); // sample ACK and EOF bits on each receiver's clock for trailer checks (implies enableAckTiming)
        double busLength @unit(m) = default(0m); // default cable length used when nodePositions is empty
        double propagationSpeed @unit(mps) = default(2e8mps); // signal propagation speed along the wired CAN bus
        string nodePositions = default(""); // optional comma-separated linear bus offsets in meters, one per port[] index
        // Use attached CanPhy controllers for arbitration, fault monitoring and flag drive.
        // By default arbitration is evaluated in bit order during bid resolution.
        bool enableControllerMonitoring = default(false);
        // For simultaneous Classical, FD and XL bids at the bus rate, sample each
        // propagated drive at the contender's own phase. Requires controller
        // monitoring and a zero arbitration window. Pair delays must be less
        // than one bit. Loss occurs at the sample regardless of the setting
        // below. enablePropagationDelay separately checks the receiver budget.
        bool enableLocalArbitration = default(false);
        // For equal clocks a propagated falling edge can lengthen Phase_Seg1
        // of a recessive contender by up to SJW. Requires local arbitration,
        // Classical or FD bids, and enableBitTimingCheck on each bidding PHY.
        bool enableLocalResynchronization = default(false);
        bool reportArbitrationLossAtBitTime = default(false); // delay CAN_SIG_ARB_LOST notifications until the exact losing bit time
        @signal[canReceiverSample](type=long); // Analytical samples emitted in calculation order, 2 * port index + level
        @signal[canReceiverSampleTime](type=simtime_t); // Analytical offset from SOF, immediately after canReceiverSample
        @signal[canReceiverXlAckSample](type=long); // Calculated XL receiver validation sample, 2 * port + dominant level
        @signal[canReceiverEofFault](type=long); // Calculated dominant fault sample, 2 * port + 1 for final EOF or + 0 for penultimate EOF
        @signal[canReceiverOverload](type=long); // Receiver port reacting to a dominant final EOF bit
        @signal[canReceiverAckDelimiter](type=long); // Analytical receiver delimiter sample: 2 * port index + dominant level
        @signal[canAckPulseScheduled](type=long); // Receiver port, with the local interval in CanAckPulse details
        @signal[canReceiverResync](type=long); // Nonzero correction in time quanta, after the corresponding canReceiverSample
        @signal[canProtocolException](type=long); // 2 * port index + 1 on entry, + 0 after reintegration
        @signal[canWireValidationError](type=long); // Error type found by the shared wire bitstream validator
        @signal[canAckContributor](type=long); // Each contributing receiver port at a transmitter sample or untimed ACK decision
        @signal[canAckSample](type=long); // ACK sample: 2 * observing port index + 1 for dominant, + 0 for recessive
        @signal[packetReceived](type=cPacket); // emitted with each delivered CanSignal upon successful frame reception
        @signal[canBusArbitrationTime](type=simtime_t); // emitted with the elapsed duration of each arbitration phase
        @signal[canBusDataTime](type=simtime_t); // emitted with the elapsed duration of each active frame data phase
        @signal[canBusErrorTime](type=simtime_t); // emitted with the elapsed duration of each error-frame phase
        @signal[canBusOverloadTime](type=simtime_t); // emitted with the elapsed duration of each overload-frame phase
        @signal[canBusIfsTime](type=simtime_t); // emitted with the elapsed duration of each Intermission (IFS) phase
        @signal[canBusNominalTime](type=simtime_t); // emitted with bus occupancy time spent at nominal bit rate
        @signal[canBusDataRateTime](type=simtime_t); // emitted with bus occupancy time spent at fast FD or XL data bit rate
        @statistic[canAckContributor](title="Acknowledging receiver port"; record=vector?; interpolationmode=none);
        @statistic[packetReceived](title="bus frames"; source=packetReceived; record=count; interpolationmode=none); // total count of frames delivered by the bus
        @statistic[canBusArbitrationTime](title="bus arbitration phase time"; record=sum; unit=s; interpolationmode=none); // cumulative bus time spent in arbitration
        @statistic[canBusDataTime](title="bus data phase time"; record=sum; unit=s; interpolationmode=none); // cumulative bus time spent in frame transmission
        @statistic[canBusErrorTime](title="bus error phase time"; record=sum; unit=s; interpolationmode=none); // cumulative bus time spent in error frames
        @statistic[canBusOverloadTime](title="bus overload phase time"; record=sum; unit=s; interpolationmode=none); // cumulative bus time spent in overload frames
        @statistic[canBusIfsTime](title="bus IFS phase time"; record=sum; unit=s; interpolationmode=none); // cumulative bus time spent in Intermission (IFS)
        @statistic[canBusNominalTime](title="bus nominal-bitrate occupancy time"; record=sum; unit=s; interpolationmode=none); // cumulative occupancy at nominal bit rate
        @statistic[canBusDataRateTime](title="bus data-bitrate occupancy time"; record=sum; unit=s; interpolationmode=none); // cumulative occupancy at fast FD/XL data bit rate
    gates:
        inout port[]; // bidirectional bus port vector connecting attached CanPhy transceivers
}
