//
// Copyright (C) 2026 OpenSim Ltd.
//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#include "rodas/linklayer/can/common/CanLatestValueQueue.h"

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

bool CanLatestValueQueue::canPushPacket(Packet *packet, const cGate *gate) const
{
    if (packetDropperFunction != nullptr)
        return true;
    CanArbitrationKey newKey;
    if (tryExtractKey(packet, newKey)) {
        int matchingCount = 0;
        b matchingLength = b(0);
        for (cQueue::Iterator it(queue); !it.end(); ++it) {
            Packet *existing = check_and_cast<Packet *>(*it);
            CanArbitrationKey oldKey;
            if (tryExtractKey(existing, oldKey) && CanBitTiming::compareArbitrationPriority(oldKey, newKey) == 0) {
                ++matchingCount;
                matchingLength += existing->getDataLength();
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

void CanLatestValueQueue::pushPacket(Packet *packet, const cGate *gate)
{
    Enter_Method("pushPacket");
    CanArbitrationKey newKey;
    if (tryExtractKey(packet, newKey)) {
        for (cQueue::Iterator it(queue, true); !it.end(); ) {
            Packet *existing = check_and_cast<Packet *>(*it);
            --it; // Advance before removing the current item.
            CanArbitrationKey oldKey;
            if (tryExtractKey(existing, oldKey) && CanBitTiming::compareArbitrationPriority(oldKey, newKey) == 0) {
                removePacket(existing);
                delete existing;
            }
        }
    }
    PacketQueue::pushPacket(packet, gate);
}

} // namespace can
} // namespace inet
