// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once
#include "rodas/applications/automotive/Wire.h"
#include <map>
#include <optional>
#include <tuple>

namespace inet::someip {

using automotive::wire::Bytes;
// Active session handling reserves zero (PRS_SOMEIP_00933 and 00521).
inline uint16_t nextSessionId(uint16_t previous)
{
    return previous == 0xffff ? 1 : previous + 1;
}

struct Frame {
    uint16_t service = 0, method = 0, client = 0, session = 0;
    uint8_t type = 2, code = 0;
    Bytes payload;
    Bytes encode() const;
    static Frame decode(const Bytes& bytes);
    // Expand a bounded SD datagram into single entries with local option indices.
    std::vector<Frame> discoveryEntries() const;
    std::vector<Frame> segment(size_t size = 1392) const;
};

struct Subscription {
    bool ack = false, multicast = false;
    uint16_t service = 0, instance = 0, group = 0;
    uint32_t ttl = 0, address = 0;
    uint16_t port = 0;
    bool reboot = true;
    Frame encode(uint16_t session) const;
    static Subscription decode(const Frame& frame);
};

struct ReassemblyConfig {
    size_t maxPayloadBytes = 65528;
    size_t maxPeers = 32;
    bool cancelOnConflict = false;
};

// One configured message ID and base type per assembler. The tuple separates
// peers and allows only one live session per peer.
class Assembler {
    struct Buffer {
        uint16_t session;
        int64_t expiry;
        size_t begin, end;
        bool final = false, closed = false;
        Bytes data;
    };
    std::map<std::tuple<uint32_t, uint16_t, uint16_t>, Buffer> buffers;
    uint16_t service, method;
    uint8_t messageType;
    ReassemblyConfig config;

  public:
    Assembler(uint16_t service, uint16_t method, uint8_t messageType = 2, ReassemblyConfig config = {});
    std::optional<Frame> accept(uint32_t address, uint16_t port, Frame segment, int64_t nowMs);
};

} // namespace inet::someip
