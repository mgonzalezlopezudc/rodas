// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once
#include <optional>
#include "rodas/applications/its/ItsFacilitiesCodec.h"

namespace inet::its::priority {

enum class Action { REQUEST = 1, UPDATE, CANCEL };
enum class Decision { PROCESSING = 2, GRANTED = 4, REJECTED = 5 };
struct Movement {
    uint32_t requester = 0;
    int id = 0, version = 0;
    int inbound = 0, outbound = 0;
    int64_t arrivalMs = 0;
    int durationMs = 0;
    Decision decision = Decision::PROCESSING;
    int64_t expiry() const { return arrivalMs + durationMs; }
};
struct Message {
    uint32_t sender = 0;
    int intersection = 0, sequence = 0, revision = 0;
    int64_t timeMs = 0;
    Action action = Action::REQUEST;
    std::vector<Movement> entries;
};

using Bytes = std::vector<uint8_t>;
std::optional<Decision> matchStatus(const Message& status, const Message& request,
                                    uint32_t controller, int previousRevision, int64_t nowMs);
bool canReplace(const Message& m, const Movement& old, bool cancelled, int64_t nowMs);
Bytes encode(const Message& m, int port);
Message decode(const Bytes& data, int port);
inline bool newer(int a, int b) { return a != b && (a - b + 128) % 128 < 64; }

} // namespace inet::its::priority
