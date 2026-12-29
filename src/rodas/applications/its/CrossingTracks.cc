// SPDX-License-Identifier: LGPL-3.0-or-later
#include "rodas/applications/its/CrossingTracks.h"

namespace inet::its::cpm {

void ObjectIds::expire(int64_t nowMs)
{
    for (auto it = reservedUntil.begin(); it != reservedUntil.end(); )
        if (it->second <= nowMs)
            it = reservedUntil.erase(it);
        else
            ++it;
}

uint16_t ObjectIds::allocate(int64_t nowMs, cRNG *rng)
{
    if (reservedUntil.size() == 65536)
        throw cRuntimeError("CPM ID space exhausted");
    uint16_t id;
    do {
        id = rng->intRand(65536);
    } while (!available(id));
    retain(id, nowMs);
    return id;
}

bool CrossingTracks::update(TrackKey key, Detection detection, simtime_t now, simtime_t maxAge)
{
    auto it = observations.find(key);
    if (detection.measured > now || now - detection.measured > maxAge ||
        (it != observations.end() && it->second.measured >= detection.measured))
        return false;
    observations[key] = detection;
    return true;
}

void CrossingTracks::expire(simtime_t now, simtime_t maxAge)
{
    for (auto it = observations.begin(); it != observations.end(); )
        if (now - it->second.measured > maxAge)
            it = observations.erase(it);
        else
            ++it;
}

std::vector<Estimate> CrossingTracks::predict(simtime_t now, Association policy, double distance, double speed) const
{
    auto projected = observations;
    for (auto& [key, state] : projected)
        state.centre += state.velocity * (now - state.measured).dbl();

    // Only merge complete, isolated groups with at most one observation
    // per station. A chain A-B-C alone is insufficient to identify A with C.
    std::map<TrackKey, std::set<TrackKey>> groups;
    for (const auto& [key, a] : projected) {
        groups[key].insert(key);
        if (policy != Association::SEPARATE)
            for (const auto& [other, b] : projected)
                if (key.first != other.first && a.kind == b.kind &&
                    (a.centre - b.centre).length() <= distance && (a.velocity - b.velocity).length() <= speed)
                    groups[key].insert(other);
    }
    std::vector<Estimate> result;
    for (const auto& [key, members] : groups) {
        bool ambiguous = false;
        for (auto member : members)
            if (groups.at(member) != members)
                ambiguous = true;
        if (ambiguous) {
            result.push_back({projected.at(key), {key}, true});
            continue;
        }
        if (key != *members.begin())
            continue;
        Detection state = projected.at(key);
        Coord centre, velocity;
        for (auto member : members) {
            const auto& candidate = projected.at(member);
            if (candidate.measured > state.measured)
                state = candidate;
            centre += candidate.centre;
            velocity += candidate.velocity;
        }
        if (policy == Association::AVERAGE) {
            state.centre = centre / members.size();
            state.velocity = velocity / members.size();
        }
        result.push_back({state, {members.begin(), members.end()}});
    }
    return result;
}

} // namespace inet::its::cpm
