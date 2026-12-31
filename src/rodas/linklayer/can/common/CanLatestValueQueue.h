//
// Copyright (C) 2026 OpenSim Ltd.
//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#ifndef __INET_CANLATESTVALUEQUEUE_H
#define __INET_CANLATESTVALUEQUEUE_H

#include <map>
#include <set>

#include "rodas/linklayer/can/common/CanBitTiming.h"
#include "inet/queueing/queue/PacketQueue.h"

namespace inet {
namespace can {

/**
 * Packet queue that retains only the latest packet per CAN arbitration key.
 *
 * When a new packet is pushed, any previously queued packet with an identical
 * CSMA/CR arbitration priority (as determined by CanArbitrationKey) is removed
 * and deleted so stale values are superseded without filling the queue.
 */
class INET_API CanLatestValueQueue : public queueing::PacketQueue
{
  private:
    struct ArbitrationOrder {
        bool operator()(const CanArbitrationKey& a, const CanArbitrationKey& b) const {
            return CanBitTiming::compareArbitrationPriority(a, b) < 0;
        }
    };

    // The INET queue owns the packets. Index all of them or none of them.
    bool useIndex = false;
    std::map<CanArbitrationKey, Packet *, ArbitrationOrder> byPriority;
    mutable std::set<Packet *> exposedPackets;

    bool indexIsCurrent() const;
    void clearIndex();
    void removeMatchingPackets(const CanArbitrationKey& key);
    void pushIndexedPacket(Packet *packet);

  protected:
    virtual void initialize(int stage) override;
    virtual void emit(simsignal_t signal, cObject *object, cObject *details = nullptr) override;

    /**
     * Attempts to extract the CAN arbitration key from a packet.
     *
     * Inspects the packet's CanReq tag first, falling back to a leading
     * CanFrameHeader chunk if present.
     *
     * @param packet Packet to inspect.
     * @param key Output parameter populated with the extracted arbitration key.
     * @return True if an arbitration key was extracted, false otherwise.
     */
    static bool tryExtractKey(const Packet *packet, CanArbitrationKey& key);

  public:
    using PacketQueue::canPullPacket;
    virtual Packet *getPacket(int index) const override;
    virtual Packet *canPullPacket(const cGate *gate, const queueing::IPacketFilterFunction *filter) const override;

    /**
     * Checks whether a packet can be pushed, accounting for queued entries that
     * share its arbitration key and will be evicted upon insertion.
     *
     * @param packet Packet proposed for insertion.
     * @param gate Input gate on which the packet arrives.
     * @return True if the packet can be accepted by the queue.
     */
    virtual bool canPushPacket(Packet *packet, const cGate *gate) const override;

    /**
     * Pushes a packet into the queue after evicting any existing packets with
     * the same CAN arbitration key.
     *
     * @param packet Packet to enqueue.
     * @param gate Input gate on which the packet arrives.
     */
    virtual void pushPacket(Packet *packet, const cGate *gate) override;
};

} // namespace can
} // namespace inet

#endif
