// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once
#include <array>
#include <cstdint>

namespace inet {
// This is the 5G-LENA simulator header representation, not a 38.212 bitstream.
struct Pc5Sci1 {
    uint8_t priority, mcs, format;
    uint16_t periodMs, subchannels;
    uint8_t start, length, maxReservations;
    std::array<uint8_t, 12> encode() const {
        return {priority, mcs, format, uint8_t(periodMs >> 8), uint8_t(periodMs),
                uint8_t(subchannels >> 8), uint8_t(subchannels), start, length, maxReservations, 255, 255};
    }
    static Pc5Sci1 decode(const std::array<uint8_t, 12>& b) {
        return {b[0], b[1], b[2], uint16_t((b[3] << 8) | b[4]),
                uint16_t((b[5] << 8) | b[6]), b[7], b[8], b[9]};
    }
};
struct Pc5Sci2 {
    uint8_t harq, ndi, rv, source;
    uint16_t destination;
    uint8_t feedback, cast, csi;
    std::array<uint8_t, 5> encode() const {
        uint32_t v = (uint32_t(harq & 15) << 28) | (uint32_t(ndi & 1) << 27) |
                     (uint32_t(rv & 3) << 25) | (uint32_t(source) << 17) |
                     (uint32_t(destination) << 1) | (feedback & 1);
        return {uint8_t(v >> 24), uint8_t(v >> 16), uint8_t(v >> 8), uint8_t(v),
                uint8_t(((feedback & 1) << 7) | ((cast & 3) << 5) | ((csi & 1) << 4))};
    }
    static Pc5Sci2 decode(const std::array<uint8_t, 5>& b) {
        uint32_t v = (uint32_t(b[0]) << 24) | (uint32_t(b[1]) << 16) | (uint32_t(b[2]) << 8) | b[3];
        return {uint8_t(v >> 28), uint8_t((v >> 27) & 1), uint8_t((v >> 25) & 3),
                uint8_t((v >> 17) & 255), uint16_t((v >> 1) & 65535), uint8_t(v & 1),
                uint8_t((b[4] >> 5) & 3), uint8_t((b[4] >> 4) & 1)};
    }
};
}
