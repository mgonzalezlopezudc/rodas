// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once
#include <cstdint>
#include <stdexcept>
#include <vector>

namespace inet {
// TS 24.587 bounded profile: one 32-bit service, two-octet application ID,
// two security-capability octets, no protection, and one create flow/PQI.
struct Pc5Messages {
    using Bytes = std::vector<uint8_t>;
    struct Fields { uint8_t type, sequence, service, id, pqi, cause; };
    static bool validPqi(unsigned pqi) {
        return (pqi >= 21 && pqi <= 23) || (pqi >= 55 && pqi <= 59) ||
               (pqi >= 90 && pqi <= 91) || (pqi >= 128 && pqi <= 254);
    }
    static Bytes encode(Fields f) {
        if (f.type == 1) return {1, f.sequence, 4, 0, 0, 0, f.service, 2, 0, f.id, 2, 0, 0, 0};
        if (f.type == 2 && validPqi(f.pqi)) return {2, f.sequence, 2, 0, f.id, 0, 11, 1, 0x20, 0x41,
                                          4, 0, 0, 0, f.service, 1, 1, f.pqi, 0};
        if (f.type == 3 && f.cause) return {3, f.sequence, f.cause};
        throw std::invalid_argument("unsupported PC5-S message");
    }
    static Fields decode(const Bytes& b) {
        if (b.size() < 3) throw std::invalid_argument("short PC5-S message");
        Fields f{b[0], b[1], 0, 0, 0, 0};
        if (f.type == 1 && b.size() == 14) { f.service = b[6]; f.id = b[9]; }
        else if (f.type == 2 && b.size() == 19) { f.id = b[4]; f.service = b[14]; f.pqi = b[17]; }
        else if (f.type == 3 && b.size() == 3) f.cause = b[2];
        else throw std::invalid_argument("unsupported PC5-S message length");
        if (encode(f) != b) throw std::invalid_argument("unsupported PC5-S message fields");
        return f;
    }
};
}
