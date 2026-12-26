// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once
#include <cstdint>
#include <stdexcept>
#include <vector>

namespace inet::automotive::wire {

using Bytes = std::vector<uint8_t>;

inline uint32_t read(const Bytes& data, size_t pos, size_t length)
{
    uint32_t value = 0;
    for (size_t i = 0; i < length; ++i)
        value = (value << 8) | data.at(pos + i);
    return value;
}

inline void put(Bytes& data, size_t pos, size_t length, uint32_t value)
{
    while (length) {
        data.at(pos + --length) = value;
        value >>= 8;
    }
}

// Both protocols count bytes after the first eight. Inspect the header
// before buffering the body, even if a single read contains many frames.
class StreamReader {
    Bytes pending;
    size_t expected = 8;

  public:
    void reset() { pending.clear(); expected = 8; }

    template<typename Header, typename Frame>
    void feed(const Bytes& bytes, Header validate, Frame deliver)
    {
        for (auto byte : bytes) {
            pending.push_back(byte);
            if (pending.size() == 8) {
                validate(pending);
                auto size = read(pending, 4, 4);
                if (size > 65536)
                    throw std::invalid_argument("Message too long");
                expected = 8 + size;
            }
            if (pending.size() == expected) {
                Bytes complete;
                pending.swap(complete);
                expected = 8;
                deliver(complete);
            }
        }
    }
};

} // namespace inet::automotive::wire
