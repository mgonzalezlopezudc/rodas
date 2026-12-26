//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.physicallayer.wired.flexray;

import inet.common.SimpleModule;

//
// Sends and receives digital signals on one 10 Mbit/s FlexRay channel.
//
// The transmitter adds start and end sequences to a frame and sends each byte
// with a two-bit start sequence. A dynamic frame can also have a trailing
// sequence. A `txUpdate` allows the sender to shorten an ongoing transmission
// on ~FlexRayWire. During wakeup and startup the transmitter can also drive the
// wire low for a specified time.
//
// The receiver samples the byte start sequence against its local
// ~OscillatorBasedClock and checks for overlapping transmissions. It reports
// frame activity, the 80-bit threshold, startup collision avoidance symbols,
// 11-bit idle delimiters, wakeup patterns and collisions to ~FlexRayController.
//
// @see ~FlexRayController, ~FlexRayInterface, ~FlexRayWire, ~FlexRayActiveStar, ~OscillatorBasedClock
//
simple FlexRayPhy extends SimpleModule
{
    parameters:
        string clockModule; // Path to the node's ~OscillatorBasedClock module used for bit timing and reference strobe capture.
        bool initiallyAwake; // Whether the bus driver starts enabled (`true`) or asleep listening for remote wakeup (`false`).
        @class(::inet::flexray::FlexRayPhy);
        @display("i=rodas/flexray_phy");
        @signal[wireTransmissionStarted](type=cPacket);
        @signal[wireTransmissionEnded](type=long);
        @signal[wireReceptionStarted](type=cPacket);
        @signal[wireReceptionUpdated](type=cPacket);
        @signal[packetReceivedFromLower](type=inet::Packet);
        @signal[channelIdle](type=simtime_t);
        @signal[remoteWakeup](type=long);
        @signal[collisionWireLow](type=bool); // Combined incoming level while monitoring a wakeup collision.
        @signal[frameTransmissionStarted](type=long);
        @statistic[frameTransmissionStarted](record=vector);
    gates:
        input controllerIn; // Receives transmission, abort, driver-enable, and wakeup-configuration commands from ~FlexRayController.
        output controllerOut; // Sends physical-layer event indications (start, reference strobe, header, decoded frame, error, idle, CAS, wakeup) to ~FlexRayController.
        inout wire; // Bidirectional 10 Mbit/s wired interface connected to a ~FlexRayWire channel.
}
