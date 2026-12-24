//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#include "rodas/linklayer/flexray/FlexRayController.h"

#include "inet/clock/common/ClockEvent_m.h"
#include "rodas/linklayer/flexray/FlexRayHeader_m.h"
#include "rodas/physicallayer/wired/flexray/FlexRayWireSignal.h"

namespace inet::flexray {

int FlexRayController::minislotStart(int index) const
{
    return cycle->getDynamicStart() + (index - 1) * cycle->minislot;
}

int FlexRayController::currentMinislot(clocktime_t now) const
{
    int lo = 1;
    int hi = cycle->minislots + 1;
    while (lo < hi) {
        int mid = (lo + hi + 1) / 2;
        if (timeAtMacrotick(minislotStart(mid)) <= now)
            lo = mid;
        else
            hi = mid - 1;
    }
    return lo;
}

void FlexRayController::startDynamicSegment()
{
    dynamicSegment = true;
    // Without local dynamic transmit buffers, only a PHY indication can separate
    // two idle channels. Keep both slot counters and both signals active.
    sharedDynamicTimer = node->channels[0] && node->channels[1] && !channelBusy[0] && !channelBusy[1] &&
        (buffers.empty() || buffers.rbegin()->first.slotId <= cycle->staticSlots);
    for (int channel = 0; channel < 2; channel++) {
        if (node->channels[channel]) {
            dynamicChannels[channel] = {};
            startDynamicSlot(channel, 1, cycle->staticSlots + 1, boundaryTimer->getArrivalClockTime());
        }
    }
}

void FlexRayController::endDynamicSegment()
{
    if (!dynamicSegment)
        return;
    for (int channel = 0; channel < 2; channel++) {
        if (dynamicTimers[channel]->isScheduled())
            clock->cancelClockEvent(dynamicTimers[channel]);
        finishDynamicSlot(channel);
        slots[channel] = {};
    }
    dynamicSegment = false;
    sharedDynamicTimer = false;
}

void FlexRayController::startDynamicSlot(int channel, int index, int id, clocktime_t now)
{
    auto& dynamic = dynamicChannels[channel];
    bool blocked = dynamic.blockNext;
    dynamic = {};
    dynamic.index = index;
    dynamic.id = id > 2047 ? 0 : id;
    dynamic.nextIndex = index + 1;
    dynamic.start = simTime();
    emit(dynamicSlotSignals[channel], static_cast<long>(dynamic.id));
    if (dynamic.id == 0)
        return;
    // PS10 §§5.3.3–5.3.5: the minislot counter and the slot ID advance independently.
    if (!sharedDynamicTimer && !blocked && index <= node->latestTx && index < cycle->minislots - cycle->dynamicIdlePhase)
        assembleFrame(channel, dynamic.id);
    if (slots[channel].outgoing != nullptr)
        scheduleDynamic(channel, DYNAMIC_ACTION, minislotStart(index) + cycle->minislotActionPoint, now);
    else if (channelBusy[channel]) {
        // The channel may have become busy before this dynamic slot opened.
        dynamic.occupied = true;
        dynamic.threshold = channelFrameThreshold[channel];
        dynamic.elementIndex = index;
        dynamic.idleIndex = index;
    }
    else
        scheduleDynamic(channel, DYNAMIC_ADVANCE, minislotStart(dynamic.nextIndex), now);
}

void FlexRayController::scheduleDynamic(int channel, DynamicBoundary boundary, int macrotick, clocktime_t now)
{
    auto timer = dynamicTimers[channel];
    if (timer->isScheduled())
        clock->cancelClockEvent(timer);
    timer->setKind(boundary);
    if (sharedDynamicTimer && channel == 1)
        return;
    clock->scheduleClockEventAt(std::max(now, timeAtMacrotick(macrotick)), timer);
}

void FlexRayController::handleDynamicBoundary(int channel, clocktime_t now)
{
    auto& dynamic = dynamicChannels[channel];
    switch (dynamicTimers[channel]->getKind()) {
        case DYNAMIC_ACTION: {
            // Figure 3-21 reports DTS start at the end of its first bit.
            int bitsThroughDtsStart = cycle->tssBits + 1 + 10 * B(slots[channel].outgoing->getDataLength()).get() + 3;
            auto dtsStart = now + ClockTime(100 * bitsThroughDtsStart, SIMTIME_NS);
            int cutoff = cycle->minislots - cycle->dynamicIdlePhase;
            int stopIndex = dynamic.index + 1;
            while (stopIndex <= cutoff && timeAtMacrotick(minislotStart(stopIndex) + cycle->minislotActionPoint) < dtsStart)
                stopIndex++;
            int stopMacrotick = minislotStart(stopIndex) + cycle->minislotActionPoint;
            auto stopTime = std::max(timeAtMacrotick(stopMacrotick), dtsStart);
            transmitFrame(channel, true, stopTime);
            dynamic.transmitting = true;
            if (stopIndex > cutoff)
                scheduleDynamic(channel, DYNAMIC_CUTOFF, minislotStart(cutoff) + cycle->minislotActionPoint, now);
            else {
                dynamic.nextIndex = stopIndex + cycle->dynamicIdlePhase + 1;
                scheduleDynamic(channel, DYNAMIC_ADVANCE, minislotStart(dynamic.nextIndex), now);
            }
            break;
        }
        case DYNAMIC_CUTOFF:
            EV_WARN << "Aborting transmission in dynamic slot " << dynamic.id << " in cycle " << cycleCount
                    << " on channel " << "AB"[channel] << ": dynamic segment cutoff" << endl;
            send(new FlexRayPhyCommand(FlexRayPhyCommand::ABORT), "phyOut", channel);
            emit(dynamicOverrunSignal, static_cast<long>(channel));
            finishDynamicSlot(channel);
            dynamic.id = 0;
            break;
        case DYNAMIC_RESYNC:
            // PS10 Figure 5-21 advances the slot counter while reception continues.
            finishDynamicSlot(channel);
            dynamic.id = dynamic.id == 2047 ? 0 : dynamic.id + 1;
            emit(dynamicSlotSignals[channel], static_cast<long>(dynamic.id));
            dynamic.elementIndex++;
            if (dynamic.id != 0 && dynamic.nextIndex != 0)
                scheduleDynamic(channel, DYNAMIC_ADVANCE, minislotStart(dynamic.nextIndex), now);
            break;
        case DYNAMIC_ADVANCE: {
            int id = dynamic.id + (dynamic.skipSlot ? 2 : 1);
            int index = dynamic.nextIndex;
            finishDynamicSlot(channel);
            if (index <= cycle->minislots)
                startDynamicSlot(channel, index, id, now);
            break;
        }
        default:
            throw cRuntimeError("Unknown FlexRay dynamic boundary");
    }
}

void FlexRayController::finishDynamicSlot(int channel)
{
    auto& slot = slots[channel];
    if (slot.incoming != nullptr)
        deliverFrame(channel, *slot.incoming);
    commitTransmission(slot);
    slot = {};
}

void FlexRayController::handleDynamicEvent(int channel, FlexRayPhyEvent& event)
{
    if (sharedDynamicTimer) {
        // Restore B's pending advance before either channel can cancel or retime it.
        sharedDynamicTimer = false;
        if (dynamicTimers[0]->isScheduled())
            clock->scheduleClockEventAt(dynamicTimers[0]->getArrivalClockTime(), dynamicTimers[1]);
    }
    auto& dynamic = dynamicChannels[channel];
    auto& slot = slots[channel];
    if (dynamic.id == 0)
        return;
    if (event.event == FlexRayPhyEvent::FRAME_SENT) {
        slot.frameSent = true;
        emit(frameSentSignal, event.getEncapsulatedPacket());
        return;
    }
    if (dynamic.transmitting)
        return;
    auto now = clock->getClockTime();
    int index = currentMinislot(now);
    auto timer = dynamicTimers[channel];
    bool resyncPending = timer->isScheduled() && timer->getKind() == DYNAMIC_RESYNC;
    switch (event.event) {
        case FlexRayPhyEvent::START:
            if (dynamic.skipSlot && dynamic.nextIndex == index + 1 && timer->isScheduled()) {
                // A new element in the second minislot of the noise-occupied slot
                // replaces the double increment if reception is still in progress.
                dynamic.skipSlot = false;
                dynamic.blockNext = false;
                dynamic.start = event.start;
                dynamic.idleIndex = index;
                dynamic.nextIndex = 0;
                timer->setKind(DYNAMIC_RESYNC);
            }
            else {
                if (!dynamic.occupied) {
                    dynamic.occupied = true;
                    dynamic.elementIndex = index;
                }
                if (!resyncPending && !dynamic.dts && timer->isScheduled())
                    clock->cancelClockEvent(timer);
            }
            break;
        case FlexRayPhyEvent::THRESHOLD:
            dynamic.threshold = true;
            break;
        case FlexRayPhyEvent::DTS:
            dynamic.dts = true;
            dynamic.nextIndex = index + cycle->dynamicIdlePhase + 1;
            EV_DEBUG << "Received dynamic trailing sequence in slot " << dynamic.id << ", cycle " << cycleCount
                     << " on channel " << "AB"[channel] << " at minislot " << index
                     << ", earliest next slot at minislot " << dynamic.nextIndex << endl;
            if (!resyncPending || dynamic.nextIndex == index + 1)
                scheduleDynamic(channel, DYNAMIC_ADVANCE, minislotStart(dynamic.nextIndex), now);
            break;
        case FlexRayPhyEvent::IDLE_START:
            dynamic.idleIndex = index;
            break;
        case FlexRayPhyEvent::IDLE:
            if (dynamic.occupied && !dynamic.dts) {
                if (dynamic.threshold) {
                    // CHIRP confirms the most recent potential idle start.
                    dynamic.nextIndex = std::max(index + 1, dynamic.idleIndex + cycle->dynamicIdlePhase + 1);
                }
                else {
                    dynamic.nextIndex = index + 1;
                    dynamic.blockNext = index <= dynamic.elementIndex + 1;
                    dynamic.skipSlot = index == dynamic.elementIndex + 1;
                }
                scheduleDynamic(channel, DYNAMIC_ADVANCE, minislotStart(dynamic.nextIndex), now);
            }
            else if (resyncPending)
                scheduleDynamic(channel, DYNAMIC_ADVANCE, minislotStart(dynamic.nextIndex), now);
            break;
        case FlexRayPhyEvent::DECODED:
            receiveFrame(channel, event);
            break;
        case FlexRayPhyEvent::ERROR:
            emit(frameRejectedSignal, event.reason);
            break;
        default:
            break;
    }
}

} // namespace inet::flexray
