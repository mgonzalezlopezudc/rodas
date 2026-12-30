// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once

#include <omnetpp.h>
#include <cstddef>
#include <cstdint>
#include <vector>
#include <string>

namespace inet::automotive {

// One simulated security association. Both endpoints retain their counters
// across warm restarts. Startup state is explicitly supplied by the experiment.
class BrakeSecurity
{
  private:
    uint32_t freshness = 0;
    using Bytes = std::vector<uint8_t>;
    bool secondKey = false;
    bool rotate = false;
    uint32_t checkpoint = 0;
    uint32_t reservedThrough = 0;
    uint32_t reservationSize = 0;
    std::string reservationFile, verifiedFile;
    void saveCounter(const std::string& path, uint32_t value);
    omnetpp::simtime_t updateAt = -1;
    Bytes calculate(const Bytes& data, uint32_t counter) const;
    void applyTrustedUpdate();

  public:
    enum Result { ACCEPTED, STALE, BAD_TAG, BAD_LENGTH };
    explicit BrakeSecurity(uint32_t initialFreshness = 0) : freshness(initialFreshness) {}
    // A trusted freshness manager is represented by a one-shot configuration
    // event. The received PDU never supplies the checkpoint or key selection.
    void configureUpdate(omnetpp::cModule& endpoint);
    // Simulated durable upper fence survives an ECU crash within this run.
    void recoverAfterCrash();
    // Verify a complete manager record received from the network.
    Result synchronize(const Bytes& record);
    void protect(Bytes& data);
    Result verify(Bytes& data, size_t authenticSize);
};

} // namespace inet::automotive
