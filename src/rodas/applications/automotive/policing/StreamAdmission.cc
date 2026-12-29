// SPDX-License-Identifier: LGPL-3.0-or-later
#include "inet/queueing/filter/BackPressureBasedFilter.h"

#include "inet/queueing/filter/LabelFilter.h"

namespace inet::automotive {

// At the zone bridge the Ethernet header and FCS have already been removed.
// Keep INET's back-pressure check so closed stream gates still discard.
class StreamAdmission : public queueing::BackPressureBasedFilter
{
  protected:
    bool oversized(const Packet *packet) const
    {
        return packet->getDataLength() > B(par("maximumSdu").intValue());
    }

    // matchesPacket() may also run during a capacity probe. Count only actual drops.
    void dropPacket(Packet *packet) override
    {
        emit(registerSignal("admissionDrop"), oversized(packet) ? 1L : 2L);
        BackPressureBasedFilter::dropPacket(packet);
    }

    bool matchesPacket(const Packet *packet) const override
    {
        return !oversized(packet)
                && BackPressureBasedFilter::matchesPacket(packet);
    }
};

Define_Module(StreamAdmission);

class StreamLabelFilter : public queueing::LabelFilter
{
  protected:
    void dropPacket(Packet *packet) override
    {
        emit(registerSignal("labelRejected"), 1L);
        LabelFilter::dropPacket(packet);
    }
};

Define_Module(StreamLabelFilter);

} // namespace inet::automotive
