// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once

#include <cstddef>
#include <cstdint>
#include <vector>

namespace inet::automotive {

// One simulated security association. Both endpoints retain their counters
// across warm restarts. Startup state is explicitly supplied by the experiment.
class BrakeSecurity
{
  private:
    uint32_t freshness = 0;
    using Bytes = std::vector<uint8_t>;
    static Bytes calculate(const Bytes& data, uint32_t counter);

  public:
    enum Result { ACCEPTED, STALE, BAD_TAG, BAD_LENGTH };
    explicit BrakeSecurity(uint32_t initialFreshness = 0) : freshness(initialFreshness) {}
    void protect(Bytes& data);
    Result verify(Bytes& data, size_t authenticSize);
};

} // namespace inet::automotive
