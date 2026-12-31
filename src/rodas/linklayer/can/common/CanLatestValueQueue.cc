//
// Copyright (C) 2026 OpenSim Ltd.
//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#include "rodas/linklayer/can/common/CanLatestValueQueue.h"

#include <cstring>
#include <iterator>
#include <vector>

#include "inet/common/Simsignals.h"
#include "rodas/linklayer/can/common/CanFrameHeader_m.h"
#include "rodas/linklayer/can/common/CanTag_m.h"

namespace inet {
namespace can {

Define_Module(CanLatestValueQueue);

bool CanLatestValueQueue::tryExtractKey(const Packet *packet, CanArbitrationKey& key)
{
    if (auto req = packet->findTag<CanReq>()) {
        key = CanArbitrationKey::fromTag(*req);
        return true;
    }
    if (packet->getDataLength() >= B(8)) {
        if (auto hdr = packet->peekAtFront<CanFrameHeader>(b(-1), Chunk::PF_ALLOW_NULLPTR)) {
            key = CanArbitrationKey::fromHeader(*hdr);
            return true;
        }
    }
    return false;
}

void CanLatestValueQueue::initialize(int stage)
{
    PacketQueue::initialize(stage);
    if (stage == INITSTAGE_LOCAL) {
        auto comparator = dynamic_cast<cObject *>(packetComparatorFunction);
        useIndex = !buffer && !packetDropperFunction && comparator &&
            std::strcmp(comparator->getClassName(), "inet::can::CanIdPacketComparator") == 0;
    }
}

Packet *CanLatestValueQueue::getPacket(int index) const
{
    auto packet = PacketQueue::getPacket(index);
    if (!byPriority.empty())
        exposedPackets.insert(packet);
    return packet;
}

Packet *CanLatestValueQueue::canPullPacket(const cGate *gate, const queueing::IPacketFilterFunction *filter) const
{
    auto packet = PacketQueue::canPullPacket(gate, filter);
    if (packet && !byPriority.empty())
        exposedPackets.insert(packet);
    return packet;
}

bool CanLatestValueQueue::indexIsCurrent() const
{
    if (!useIndex || byPriority.size() != static_cast<size_t>(queue.getLength()))
        return false;
    // getPacket() and both canPullPacket() overloads return mutable pointers.
    // A changed priority can invalidate both lookup and insertion order.
    for (auto packet : exposedPackets) {
        CanArbitrationKey key;
        if (!tryExtractKey(packet, key))
            return false;
        auto it = byPriority.find(key);
        if (it == byPriority.end() || it->second != packet)
            return false;
    }
    return true;
}

void CanLatestValueQueue::clearIndex()
{
    byPriority.clear();
    exposedPackets.clear();
}

void CanLatestValueQueue::emit(simsignal_t signal, cObject *object, cObject *details)
{
    // INET emits these after unlinking packets. Retire the entry before a
    // synchronous listener can query or modify the queue, including on pulls
    // with a filter. A bulk removal can unlink several packets per signal.
    if (!byPriority.empty() && (signal == packetRemovedSignal || signal == packetPulledSignal)) {
        auto packet = check_and_cast<Packet *>(object);
        CanArbitrationKey key;
        auto it = byPriority.end();
        if (byPriority.size() == static_cast<size_t>(queue.getLength()) + 1 && tryExtractKey(packet, key))
            it = byPriority.find(key);
        if (it == byPriority.end() || it->second != packet)
            clearIndex();
        else {
            byPriority.erase(it);
            exposedPackets.erase(packet);
        }
    }
    PacketQueue::emit(signal, object, details);
}

bool CanLatestValueQueue::canPushPacket(Packet *packet, const cGate *gate) const
{
    if (packetDropperFunction != nullptr)
        return true;
    CanArbitrationKey newKey;
    if (tryExtractKey(packet, newKey)) {
        int matchingCount = 0;
        b matchingLength = b(0);
        if (indexIsCurrent()) {
            auto it = byPriority.find(newKey);
            if (it != byPriority.end()) {
                matchingCount = 1;
                matchingLength = it->second->getDataLength();
            }
        }
        else {
            for (cQueue::Iterator it(queue); !it.end(); ++it) {
                Packet *existing = check_and_cast<Packet *>(*it);
                CanArbitrationKey oldKey;
                if (tryExtractKey(existing, oldKey) && CanBitTiming::compareArbitrationPriority(oldKey, newKey) == 0) {
                    ++matchingCount;
                    matchingLength += existing->getDataLength();
                }
            }
        }
        if (matchingCount > 0) {
            bool packetOk = (getMaxNumPackets() == -1) || (getNumPackets() - matchingCount < getMaxNumPackets());
            bool dataOk = (getMaxTotalLength() == b(-1)) || (getMaxTotalLength() - (getTotalLength() - matchingLength) >= packet->getDataLength());
            return packetOk && dataOk;
        }
    }
    return PacketQueue::canPushPacket(packet, gate);
}

void CanLatestValueQueue::removeMatchingPackets(const CanArbitrationKey& key)
{
    if (indexIsCurrent()) {
        auto it = byPriority.find(key);
        if (it != byPriority.end()) {
            auto stale = it->second;
            removePacket(stale);
            delete stale;
        }
        return;
    }

    clearIndex();
    // Never hold a queue iterator across a removal signal. A listener may
    // remove another matching packet or even reuse its address.
    std::vector<std::pair<Packet *, msgid_t>> matches;
    for (cQueue::Iterator it(queue, true); !it.end(); --it) {
        auto packet = check_and_cast<Packet *>(*it);
        CanArbitrationKey oldKey;
        if (tryExtractKey(packet, oldKey) && CanBitTiming::compareArbitrationPriority(oldKey, key) == 0)
            matches.emplace_back(packet, packet->getId());
    }
    for (auto [packet, id] : matches) {
        if (queue.contains(packet) && packet->getId() == id) {
            removePacket(packet);
            delete packet;
        }
    }
}

void CanLatestValueQueue::pushIndexedPacket(Packet *packet)
{
    // Follow PacketQueue::pushPacket for the no-buffer, no-dropper case.
    // INET has no virtual hook for just the ordered insertion.
    take(packet);
    cNamedObject started("atomicOperationStarted");
    emit(packetPushStartedSignal, packet, &started);
    EV_INFO << "Pushing packet" << EV_FIELD(packet) << EV_ENDL;

    // The start signal can change the packet or reenter the queue. If there
    // is now a duplicate, preserve INET's stable insertion and resume indexing
    // when the queue drains.
    CanArbitrationKey key;
    auto position = byPriority.end();
    if (indexIsCurrent() && tryExtractKey(packet, key)) {
        auto [it, inserted] = byPriority.emplace(key, packet);
        if (inserted)
            position = it;
    }
    if (position == byPriority.end()) {
        clearIndex();
        queue.insert(packet);
    }
    else {
        auto next = std::next(position);
        if (next != byPriority.end())
            queue.insertBefore(next->second, packet);
        else
            queue.insert(packet);
        // A caller may still hold a mutable tag in addition to the packet
        // and the temporary reference acquired here.
        if (auto req = packet->findTag<CanReq>(); req && req.use_count() > 2)
            exposedPackets.insert(packet);
    }
    if (isOverloaded())
        throw cRuntimeError("Queue is overloaded without a packet dropper");
    if (collector != nullptr && getNumPackets() != 0)
        collector.handleCanPullPacketChanged();
    cNamedObject ended("atomicOperationEnded");
    emit(packetPushEndedSignal, nullptr, &ended);
}

void CanLatestValueQueue::pushPacket(Packet *packet, const cGate *gate)
{
    Enter_Method("pushPacket");
    CanArbitrationKey newKey;
    if (tryExtractKey(packet, newKey)) {
        removeMatchingPackets(newKey);
        if (indexIsCurrent()) {
            pushIndexedPacket(packet);
            return;
        }
    }
    clearIndex();
    PacketQueue::pushPacket(packet, gate);
}

} // namespace can
} // namespace inet
