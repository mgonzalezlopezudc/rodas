// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once

#include <cstddef>
#include <cstdint>
#include <vector>

namespace inet::automotive {

// One simulated security association. Both endpoints retain their counters
// across warm restarts. A new simulation starts with synchronized state.
class BrakeSecurity
{
  private:
    uint32_t freshness = 0;
    using Bytes = std::vector<uint8_t>;
    static Bytes calculate(const Bytes& data, uint32_t counter);

  public:
    enum Result { ACCEPTED, STALE, BAD_TAG, BAD_LENGTH };
    void protect(Bytes& data);
    Result verify(Bytes& data, size_t authenticSize);
};

} // namespace inet::automotive
