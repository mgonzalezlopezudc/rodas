// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once

#include <cstdint>
#include <stdexcept>
#include <vector>

namespace inet::automotive::e2e {

using Bytes = std::vector<uint8_t>;
enum class Profile { P01, P04, P05 };
enum class Status { OK, OKSOMELOST, REPEATED, WRONGSEQUENCE, ERROR, NONEWDATA };
enum class State { NODATA, INIT, VALID, INVALID };

// Fixed layouts. P04 can cover the last eight bytes of a SOME/IP header.
struct Stream {
    Profile profile;
    uint32_t dataId;
    size_t size;
    size_t offset = 0;
    unsigned maxDelta = 2;

    unsigned modulus() const { return profile == Profile::P01 ? 15 : profile == Profile::P05 ? 256 : 65536; }
    void validate() const;
    Bytes protect(const Bytes& data, unsigned counter) const;
};

// One instance per stream, per consumer. The window is a RODAS policy
// with two consecutive good samples for recovery and two bad for loss.
class Receiver {
    Stream stream;
    unsigned previous;
    unsigned good = 0, bad = 0;
    State state = State::NODATA;
    Status verify(const Bytes& unit);

  public:
    explicit Receiver(Stream config) : stream(config), previous(config.modulus() - 1) { stream.validate(); }
    Status check(const Bytes *unit);
    State getState() const { return state; }
    bool accepts(Status status) const { return state == State::VALID && (status == Status::OK || status == Status::OKSOMELOST); }
};

} // namespace inet::automotive::e2e
