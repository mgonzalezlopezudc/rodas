// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once

#include <cstdint>
#include <vector>
#include <omnetpp.h>

namespace inet::automotive::acf {

using Bytes = std::vector<uint8_t>;

// TSCF version 0 with valid presentation and CAN message timestamps.
struct Record {
    uint32_t id = 0;
    bool extended = false, fd = false, brs = false, esi = false;
    uint8_t bus = 0;
    uint64_t ingressNs = 0;
    Bytes data;

    size_t wireSize() const { return 16 + (data.size() + 3) / 4 * 4; }
};

struct Batch {
    uint64_t stream = 0;
    uint8_t sequence = 0;
    uint32_t presentationNs = 0;
    std::vector<Record> records;
};

constexpr size_t HEADER_BYTES = 24;
constexpr size_t MAX_BYTES = 1500;

Bytes encode(const Batch& batch);
Batch decode(const Bytes& bytes);

// A single stream has one partially assembled Ethernet payload. A route
// budget is relative to CAN receipt, in the simulator's full precision.
class Buffer
{
  private:
    size_t used = HEADER_BYTES;
    size_t limit;
    omnetpp::simtime_t expiry;
    std::vector<Record> pending;

  public:
    explicit Buffer(size_t maxBytes = MAX_BYTES);
    bool empty() const { return pending.empty(); }
    omnetpp::simtime_t deadline() const { return expiry; }
    bool canHold(const Record& record) const { return record.wireSize() <= limit - HEADER_BYTES; }
    bool fits(const Record& record) const { return record.wireSize() <= limit - used; }
    bool due(omnetpp::simtime_t now) const { return !empty() && (used == limit || now >= expiry); }
    void append(Record record, omnetpp::simtime_t deadline);
    std::vector<Record> take();
};

} // namespace inet::automotive::acf
