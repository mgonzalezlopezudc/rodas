//
// Copyright (C) 2026 OpenSim Ltd.
//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.linklayer.can.common;

import inet.queueing.queue.PacketQueue;

//
// Keeps the newest waiting CAN frame for each arbitration key.
//
// An electronic control unit (ECU) can have a mailbox for the latest sensor
// value. If two updates arrive before the first leaves the queue, the second
// replaces the first. A frame already removed from the queue is unaffected.
//
// The key combines the frame format, CAN identifier and remote transmission
// request (RTR) flag. The queue reads it from ~CanReq or ~CanFrameHeader.
// A replacement can reuse the space occupied by the older value even when
// the queue is full. Use a regular ~PacketQueue if every sample must wait
// for its own turn.
//
// @see ~CanInterface, ~CanMac
//
simple CanLatestValueQueue extends PacketQueue
{
    parameters:
        @class(CanLatestValueQueue);
        @display("i=rodas/can_queue");
}
