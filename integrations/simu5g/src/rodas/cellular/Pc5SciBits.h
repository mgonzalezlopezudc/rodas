// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once
#include <array>
#include <cstdint>
#include <stdexcept>

namespace inet {
// TS 38.212 1-A/2-A, restricted to at most two transmission resources, one DMRS
// pattern, no additional MCS table or reserved bits, and period list 0..1000 ms.
struct Pc5SciBits {
    struct Bits {
        std::array<uint8_t, 5> bytes{};
        unsigned pos = 0;
        void put(unsigned value, unsigned width) {
            if (width > 32 || pos > bytes.size() * 8 - width)
                throw std::invalid_argument("SCI bit buffer overflow");
            if (width < 32 && value >= (1u << width)) throw std::invalid_argument("SCI field overflow");
            for (unsigned i = width; i; --i, ++pos)
                bytes[pos / 8] |= ((value >> (i - 1)) & 1) << (7 - pos % 8);
        }
        unsigned get(unsigned width) {
            if (width > 32 || pos > bytes.size() * 8 - width)
                throw std::invalid_argument("SCI bit buffer overflow");
            unsigned value = 0;
            for (unsigned i = 0; i < width; ++i, ++pos)
                value = (value << 1) | ((bytes[pos / 8] >> (7 - pos % 8)) & 1);
            return value;
        }
    };
    struct First { unsigned priority, period, mcs; unsigned start = 0, length = 1, nextStart = 0, offset = 0; };
    struct Second { unsigned harq, ndi, rv, source, destination, feedback, cast, csi; };
    static Bits encodeFirst(First f, unsigned channels, bool psfch, bool occasion) {
        if (f.priority < 1 || f.priority > 8 || f.period > 1000 || f.period % 100 || f.mcs > 28 || channels < 1 || channels > 2)
            throw std::invalid_argument("unsupported SCI 1-A");
        if (!f.length || f.length > channels || f.start + f.length > channels ||
            f.nextStart + f.length > channels || f.offset > 31 || (!f.offset && f.nextStart))
            throw std::invalid_argument("unsupported SCI resources");
        unsigned friv = f.nextStart;
        for (unsigned i = 1; i < f.length; ++i) friv += channels + 1 - i;
        Bits b;
        b.put(f.priority - 1, 3); b.put(friv, channels == 2 ? 2 : 0);
        b.put(f.offset, 5); b.put(f.period / 100, 4); // TRIV and index in configured period list
        b.put(0, 2); b.put(0, 2); b.put(0, 1); b.put(f.mcs, 5);
        if (psfch) b.put(occasion, 1);
        return b;
    }
    static First decodeFirst(Bits b, unsigned channels, bool psfch, unsigned start = 0) {
        if (channels < 1 || channels > 2 || b.pos != 22u + (channels == 2 ? 2 : 0) + psfch)
            throw std::invalid_argument("unsupported SCI 1-A length");
        b.pos = 0;
        First f{};
        f.priority = b.get(3) + 1;
        unsigned friv = b.get(channels == 2 ? 2 : 0);
        f.offset = b.get(5);
        f.start = start;
        f.length = 1;
        while (f.length <= channels && friv >= channels + 1 - f.length) {
            friv -= channels + 1 - f.length;
            ++f.length;
        }
        f.nextStart = friv;
        if (f.length > channels || f.start + f.length > channels ||
            f.nextStart + f.length > channels || (!f.offset && f.nextStart))
            throw std::invalid_argument("unsupported SCI resources");
        f.period = b.get(4) * 100;
        if (f.period > 1000 || b.get(2) || b.get(2) || b.get(1)) throw std::invalid_argument("unsupported SCI fields");
        f.mcs = b.get(5);
        if (f.mcs > 28) throw std::invalid_argument("unsupported SCI MCS");
        if (psfch) b.get(1);
        return f;
    }
    static Bits encodeSecond(Second s) {
        Bits b;
        b.put(s.harq, 4);
        b.put(s.ndi, 1);
        b.put(s.rv, 2);
        b.put(s.source, 8);
        b.put(s.destination, 16);
        b.put(s.feedback, 1);
        b.put(s.cast, 2);
        b.put(s.csi, 1);
        return b;
    }
    static Second decodeSecond(Bits b) {
        if (b.pos != 35)
            throw std::invalid_argument("unsupported SCI 2-A length");
        b.pos = 0;
        return {b.get(4), b.get(1), b.get(2), b.get(8), b.get(16), b.get(1), b.get(2), b.get(1)};
    }
};
}
