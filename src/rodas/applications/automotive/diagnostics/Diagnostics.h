// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once
#include "rodas/applications/automotive/Wire.h"

namespace inet::automotive::diagnostics {

using wire::Bytes;

struct UdsServer {
    bool extended = false;
    int64_t expiryMs = 0;
    int inactivityMs = 5000;
    Bytes read(const Bytes& request, int64_t nowMs);
};

struct UdsClient {
    Bytes request;
    int64_t deadlineMs = 0;
    bool active = false;
    bool timedOut(int64_t nowMs) const { return active && nowMs >= deadlineMs; }
    void start(const Bytes& bytes, int64_t nowMs, int p2Ms);
    bool receive(const Bytes& response, int64_t nowMs, int p2StarMs);
};

inline bool pending(const Bytes& response, uint8_t service)
{
    return response == Bytes{0x7f, service, 0x78};
}

enum Type { NACK = 0, IDENTIFY = 1, VEHICLE = 4, ACTIVATE = 5, ACTIVATED = 6,
            DIAGNOSTIC = 0x8001, ACK = 0x8002, REJECT = 0x8003 };
Bytes frame(Type type, const Bytes& payload, uint8_t version = 3);
int headerError(const Bytes& header, bool udp);

struct Router {
    bool active = false, busy = false, quarantined = false;
    uint16_t tester = 0x0e00, target = 0x1000;
    Bytes request;
    Bytes accept(const Bytes& message, bool refuse);
    Bytes reply(const Bytes& uds);
    void disconnect();
};

} // namespace inet::automotive::diagnostics
