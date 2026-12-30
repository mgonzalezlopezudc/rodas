// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once

namespace inet {
// Local abstraction of a PC5-S exchange; this is not a serialized PC5-S PDU.
struct Pc5Signaling {
    enum class Type { Request, Accept, Reject, Timeout };
    Type type;
    int source;
    int destination;
    int service;
    int pfi;
    int pqi;
    unsigned transaction;
};
}
