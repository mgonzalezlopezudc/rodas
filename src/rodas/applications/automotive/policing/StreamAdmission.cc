// SPDX-License-Identifier: LGPL-3.0-or-later
#include "inet/queueing/filter/BackPressureBasedFilter.h"

namespace inet::automotive {

// At the zone bridge the Ethernet header and FCS have already been removed.
// Keep INET's back-pressure check so closed stream gates still discard.
class StreamAdmission : public queueing::BackPressureBasedFilter
{
  protected:
    bool matchesPacket(const Packet *packet) const override
    {
        return packet->getDataLength() <= B(par("maximumSdu").intValue())
                && BackPressureBasedFilter::matchesPacket(packet);
    }
};

Define_Module(StreamAdmission);

} // namespace inet::automotive
