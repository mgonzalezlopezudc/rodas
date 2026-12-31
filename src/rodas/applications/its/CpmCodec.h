// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once

#include <cstdint>
#include <functional>
#include <map>
#include <optional>
#include <queue>
#include <vector>
#include "rodas/applications/its/ItsFacilitiesCodec.h"

namespace inet::its::cpm {

// Planar subset of TS 103 324 V2.1.1 and CDD V2.1.1.
enum class Kind { UNKNOWN, CYCLIST, CAR, PEDESTRIAN };
inline bool isTypeA(Kind kind) { return kind == Kind::CYCLIST || kind == Kind::PEDESTRIAN; }

struct Object {
    uint16_t id = 0;
    int deltaMs = 0;
    int eastCm = 0, northCm = 0; // Bounding box centre relative to the report reference.
    int speedCms = -1, directionDecideg = -1; // Counterclockwise from east.
    int yawDecideg = -1, lengthDm = -1, quality = -1;
    Kind kind = Kind::UNKNOWN;
};
struct Report {
    uint32_t station = 0;
    int64_t timeMs = 0;
    ReferencePosition reference;
    int sensorRadiusDm = -1;
    int totalObjects = 0;
    int segment = 1, segments = 1;
    std::vector<Object> objects;
    std::optional<int> orientationDecideg; // Vehicle body clockwise from north. Absent for an RSU.
};
struct CpmReport : cObject { Report message; };

// Local sensor interface. The origin is a scene coordinate in metres.
// Only the CPM encoder converts the origin to geographic coordinates.
struct SensorFrame : cObject {
    Coord origin;
    simtime_t measured;
    std::vector<Object> objects;
};

inline Coord front(const Coord& origin, const Object& o)
{
    double yaw = o.yawDecideg * M_PI / 1800;
    return origin + Coord(o.eastCm, o.northCm, 0) * 0.01 +
        Coord(cos(yaw), sin(yaw), 0) * (o.lengthDm / 20.);
}
using Bytes = std::vector<uint8_t>;
Bytes encode(const Report& report);
Report decode(const Bytes& data);
std::vector<Bytes> assemble(const Report& report, size_t budget);

// Only exact, non-future measurements advance the per-sender track clock.
// A sibling segment can carry another object at the same reference time.
class ObservationHistory {
    using Key = std::pair<uint32_t, uint16_t>;
    std::map<Key, int64_t> latest;
    // One deadline per live track. A refresh leaves a conservative deadline,
    // repaired from the latest measurement when it reaches the front.
    using Deadline = std::pair<int64_t, Key>;
    std::priority_queue<Deadline, std::vector<Deadline>, std::greater<Deadline>> deadlines;

  public:
    bool filter(Report& report, int64_t nowMs);
};

// Inclusion history advances only after successful assembly.
struct Track {
    Object current;
    std::optional<Object> last;
    int64_t firstMs = 0, sentMs = 0, sampleMs = 0;
    double confidence = 0, success = 0;
    bool firstEvaluation = true;
    void observe(Object object, int64_t now, double certainty, bool detected);
    double utility(int64_t now) const;
    bool due(int64_t now, bool refreshGroup) const;
};

// Evaluate inclusion and utility in a fixed frame before changing the wire origin.
std::vector<Track *> selectTracks(std::map<std::string, Track>& tracks, int64_t now);

} // namespace inet::its::cpm
