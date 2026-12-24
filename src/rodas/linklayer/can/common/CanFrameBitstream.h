//
// Copyright (C) 2026 OpenSim Ltd.
//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#ifndef __INET_CANFRAMEBITSTREAM_H
#define __INET_CANFRAMEBITSTREAM_H

#include <cstdint>
#include <vector>

#include "inet/common/INETDefs.h"

namespace inet {
namespace can {

/**
 * Bit-stuffing model used when calculating CAN frame duration.
 */
enum class CanStuffingMode {
    EXACT,      ///< Compute exact dynamic and fixed stuff bits from the actual frame bitstream.
    AVERAGE,    ///< Estimate dynamic stuffing using the empirical average (~1 stuff bit per 20 bits).
    WORST_CASE, ///< Assume worst-case dynamic stuffing (floor((rawLen - 1) / 4)).
    NONE        ///< Omit dynamic stuff bits from duration estimates.
};

/**
 * On-wire bit sequence of one frame from SOF up to and including the last CRC
 * bit (CAN FD: including the stuff count and the fixed stuff bits; CAN XL:
 * through the data-phase part of DAS).
 *
 * Bits are encoded as 0 = dominant and 1 = recessive.
 */
struct INET_API CanFrameBitstream
{
    std::vector<uint8_t> bits;        ///< On-wire bit sequence (0 = dominant, 1 = recessive).
    int dataPhaseStart = 0;           ///< Index of the first bit sent at the data bit rate (`bits.size()` if no switch).
    int reservedBitIndex = -1;        ///< Bit index of FD `res` or XL `resXL` hard-synchronization edge (-1 if none).
    bool fdRateSwitch = false;        ///< True if CAN FD Bit Rate Switch (BRS) is active.
    int dynamicStuffBits = 0;         ///< Total dynamic stuff bits inserted.
    int dynamicStuffBitsNominal = 0;  ///< Dynamic stuff bits located before `dataPhaseStart`.
    int fixedStuffBits = 0;           ///< Total fixed stuff bits inserted.
    uint32_t crc = 0;                 ///< CRC-15/17/21 (CC/FD) or FCRC-32 (XL) transmitted in the frame.
    uint16_t headerCrc = 0;           ///< CAN XL 13-bit preface CRC (PCRC).
    uint16_t stuffCount = 0;          ///< CAN FD or CAN XL stuff count field (Gray code + parity).
};

} // namespace can
} // namespace inet

#endif
