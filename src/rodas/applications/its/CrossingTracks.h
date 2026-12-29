// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once

#include <set>
#include "rodas/applications/its/CpmCodec.h"

namespace inet::its::cpm {

// The local allocator never exports a truth label. A retired identifier stays
// reserved independently of the much shorter lifetime of a receiver track.
class ObjectIds
{
    std::map<uint16_t, int64_t> reservedUntil;

  public:
    void expire(int64_t nowMs);
    bool available(uint16_t id) const { return !reservedUntil.count(id); }
    void retain(uint16_t id, int64_t nowMs) { reservedUntil[id] = nowMs + 60000; }
    uint16_t allocate(int64_t nowMs, cRNG *rng);
};

using TrackKey = std::pair<uint32_t, uint16_t>;
struct Detection {
    Kind kind;
    simtime_t measured;
    Coord centre, velocity;
};

struct Estimate {
    Detection state;
    std::vector<TrackKey> members;
    bool ambiguous = false;
};

enum class Association { SEPARATE, FRESHEST, AVERAGE };

class CrossingTracks
{
    std::map<TrackKey, Detection> observations;

  public:
    bool update(TrackKey key, Detection detection, simtime_t now, simtime_t maxAge);
    void expire(simtime_t now, simtime_t maxAge);
    size_t size() const { return observations.size(); }
    std::vector<Estimate> predict(simtime_t now, Association policy, double distance, double speed) const;
};

} // namespace inet::its::cpm
