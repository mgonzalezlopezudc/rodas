// SPDX-License-Identifier: LGPL-3.0-or-later
#include "rodas/applications/its/SignalPriority.h"

namespace inet::its::priority {

std::optional<Decision> matchStatus(const Message& status, const Message& request,
                                    uint32_t controller, int previousRevision, int64_t nowMs)
{
    if (request.entries.size() != 1 || request.action == Action::CANCEL ||
        status.intersection != request.intersection || status.sender != controller ||
        status.timeMs < request.timeMs || status.timeMs > nowMs || nowMs - status.timeMs >= 10000 ||
        (previousRevision >= 0 && !newer(status.revision, previousRevision)))
        return {};
    const auto& wanted = request.entries.front();
    for (const auto& e : status.entries)
        if (e.requester == wanted.requester && e.id == wanted.id && e.version == wanted.version &&
            e.inbound == wanted.inbound && e.outbound == wanted.outbound && nowMs < wanted.expiry())
            return e.decision;
    return {};
}

bool canReplace(const Message& m, const Movement& old, bool cancelled, int64_t nowMs)
{
    // Do not reopen an expired movement with a delayed update.
    return !cancelled && nowMs < old.expiry() && newer(m.sequence, old.version);
}

// TS 103 301 V2.3.1. One intersection, station IDs, explicit lane
// references, minute and millisecond of minute. No regional extensions.
Bytes encode(const Message& m, int port)
{
    bool status = port == 2008;
    if ((!status && port != 2007) || m.entries.empty() || m.entries.size() > (status ? 32 : 1))
        throw cRuntimeError("Invalid signal message port or entry count");
    UperWriter w;
    encodePduHeader(w, status ? 10 : 9, m.sender);
    auto time = [&](int64_t ms) {
        w.integer(ms / 60000, {0, 527039});
        w.integer(ms % 60000, {0, 59999});
    };
    w.bits(status ? 6 : 14, status ? 4 : 5);
    time(m.timeMs);
    w.integer(m.sequence, {0, 127});
    w.bits(0, 5);
    if (status) {
        w.bits(0, 2);
        w.integer(m.revision, {0, 127});
        w.bits(0, 1); // absent region
        w.integer(m.intersection, {0, 65535});
        w.bits(m.entries.size() - 1, 5);
    }
    for (const auto& entry : m.entries) {
        if (entry.durationMs <= 0 || entry.durationMs >= 60000)
            throw cRuntimeError("Invalid service duration");
        if (status) {
            w.bits(62, 7);
            w.bits(1, 4);
            w.bits(entry.requester, 32);
            w.integer(entry.id, {0, 255});
            w.integer(entry.version, {0, 127});
        }
        else {
            if (entry.requester != m.sender || entry.version != m.sequence)
                throw cRuntimeError("Inconsistent SREM identity");
            w.bits(14, 5);
            w.bits(2, 3);
            w.bits(0, 1);
            w.integer(m.intersection, {0, 65535});
            w.integer(entry.id, {0, 255});
            w.bits(0, 1);
            w.integer(int(m.action), {0, 3});
        }
        for (auto lane : {entry.inbound, entry.outbound}) {
            w.bits(0, 3);
            w.integer(lane, {0, 255});
        }
        time(entry.arrivalMs);
        w.integer(entry.durationMs, {0, 65535});
        if (status)
            w.integer(int(entry.decision), {0, 15});
        else {
            w.bits(1, 10);
            w.bits(entry.requester, 32);
        }
    }
    return w.bytes();
}

Message decode(const Bytes& data, int port)
{
    bool status = port == 2008;
    if (!status && port != 2007)
        throw cRuntimeError("Unexpected priority port");
    UperReader r(data);
    Message m;
    m.sender = decodePduHeader(r, status ? 10 : 9);
    auto time = [&]() {
        auto minutes = r.integer({0, 527039});
        return minutes * 60000 + r.integer({0, 59999});
    };
    r.expect(status ? 6 : 14, status ? 4 : 5);
    m.timeMs = time();
    m.sequence = r.bits(7);
    r.expect(0, 5);
    int count = 1;
    if (status) {
        r.expect(0, 2);
        m.revision = r.bits(7);
        r.expect(0, 1);
        m.intersection = r.bits(16);
        count += r.bits(5);
    }
    while (count--) {
        Movement entry;
        if (status) {
            r.expect(62, 7);
            r.expect(1, 4);
            entry.requester = r.bits(32);
            entry.id = r.bits(8);
            entry.version = r.bits(7);
        }
        else {
            r.expect(14, 5);
            r.expect(2, 3);
            r.expect(0, 1);
            m.intersection = r.bits(16);
            entry.id = r.bits(8);
            entry.version = m.sequence;
            r.expect(0, 1);
            m.action = Action(r.bits(2));
            if (int(m.action) == 0)
                throw cRuntimeError("Reserved request type");
        }
        r.expect(0, 3);
        entry.inbound = r.bits(8);
        r.expect(0, 3);
        entry.outbound = r.bits(8);
        entry.arrivalMs = time();
        entry.durationMs = r.bits(16);
        if (!entry.durationMs || entry.durationMs >= 60000)
            throw cRuntimeError("Invalid service duration");
        if (status) {
            entry.decision = Decision(r.bits(4));
            if (entry.decision != Decision::PROCESSING && entry.decision != Decision::GRANTED && entry.decision != Decision::REJECTED)
                throw cRuntimeError("Unsupported priority status");
        }
        else {
            r.expect(1, 10);
            r.expect(m.sender, 32);
            entry.requester = m.sender;
        }
        m.entries.push_back(entry);
    }
    r.finish();
    return m;
}

} // namespace inet::its::priority
