//
// Copyright (C) 2026 OpenSim Ltd.
//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#include "rodas/physicallayer/wired/can/CanSignal_m.h"

#include <algorithm>

namespace inet {
namespace physicallayer {

// Copy the complete frame without a virtual accessor call for every bit.
void CanSignal::assignWireBits(const std::vector<uint8_t>& bits)
{
    setWireBitsArraySize(bits.size());
    if (!bits.empty())
        std::copy(bits.begin(), bits.end(), wireBits);
}

std::vector<uint8_t> CanSignal::copyWireBits() const
{
    const auto size = getWireBitsArraySize();
    if (size == 0)
        return {};
    return std::vector<uint8_t>(wireBits, wireBits + size);
}

} // namespace physicallayer
} // namespace inet
