// SPDX-License-Identifier: LGPL-3.0-or-later
#include "rodas/applications/its/CrossingTracks.h"

#include <algorithm>
#include <cmath>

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
    struct Row {
        TrackKey key;
        Detection state;
        std::vector<size_t> members;
    };
    std::vector<Row> rows;
    rows.reserve(observations.size());
    std::vector<size_t> order;
    order.reserve(observations.size());
    bool finiteX = true;
    for (const auto& [key, s] : observations) {
        size_t i = rows.size();
        rows.push_back({key, s, {i}});
        auto& state = rows.back().state;
        state.centre += state.velocity * (now - state.measured).dbl();
        finiteX &= std::isfinite(state.centre.x);
        order.push_back(i);
    }
    if (policy != Association::SEPARATE) {
        // Sorting by projected x lets us stop at the first impossible pair.
        // Fall back to visiting all pairs if x cannot be ordered reliably.
        if (finiteX)
            std::sort(order.begin(), order.end(), [&](auto i, auto j) {
                return rows[i].state.centre.x < rows[j].state.centre.x;
            });
        for (size_t u = 0; u < rows.size(); ++u) {
            size_t i = order[u];
            const auto& a = rows[i].state;
            for (size_t v = u + 1; v < rows.size(); ++v) {
                size_t j = order[v];
                const auto& b = rows[j].state;
                // Match length() even when squaring a tiny distance underflows.
                const double dx = b.centre.x - a.centre.x;
                if (finiteX && std::sqrt(dx * dx) > distance)
                    break;
                if (rows[i].key.first != rows[j].key.first && a.kind == b.kind &&
                    (a.centre - b.centre).length() <= distance && (a.velocity - b.velocity).length() <= speed) {
                    rows[i].members.push_back(j);
                    rows[j].members.push_back(i);
                }
            }
        }
        // Restore TrackKey order for group equality, ties and floating-point sums.
        for (auto& row : rows)
            std::sort(row.members.begin(), row.members.end());
    }
    std::vector<Estimate> result;
    result.reserve(rows.size());
    for (size_t i = 0; i < rows.size(); ++i) {
        // Merge only complete, isolated groups with at most one observation
        // per station. A chain A-B-C alone cannot identify A with C.
        const auto& row = rows[i];
        if (std::any_of(row.members.begin(), row.members.end(),
                [&](size_t j) { return rows[j].members != row.members; })) {
            result.push_back({row.state, {row.key}, true});
            continue;
        }
        if (i != row.members.front())
            continue;
        Detection state = row.state;
        Coord centre, velocity;
        std::vector<TrackKey> keys;
        keys.reserve(row.members.size());
        for (auto j : row.members) {
            keys.push_back(rows[j].key);
            const auto& candidate = rows[j].state;
            if (candidate.measured > state.measured)
                state = candidate;
            centre += candidate.centre;
            velocity += candidate.velocity;
        }
        if (policy == Association::AVERAGE) {
            state.centre = centre / keys.size();
            state.velocity = velocity / keys.size();
        }
        result.push_back({state, std::move(keys)});
    }
    return result;
}

} // namespace inet::its::cpm
