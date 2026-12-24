// SPDX-License-Identifier: LGPL-3.0-or-later
#ifndef __RODAS_CAN_CONFIRMATION_H
#define __RODAS_CAN_CONFIRMATION_H

#include <memory>
#include "ProtocolTest.h"

// One request on this MAC must result in one confirmation of that same tree.
inline void requireConfirmation(inet::protocoltest::ProtocolTest& test, const char *mac)
{
    using namespace inet::protocoltest;
    auto tree = std::make_shared<long>(-1);
    test.meanwhile(exactlyTimes(1, on(mac).signal("packetSentToLower")
        .filterEvent([tree](const MatchContext& c) {
            *tree = c.event.treeId;
            return true;
        }).within(0.009)))
        .meanwhile(exactlyTimes(1, on(mac).signal("canTransmissionConfirmed").within(0.009)))
        .meanwhile(exactlyTimes(1, on(mac).signal("canTransmissionConfirmed")
            .filterEvent([tree](const MatchContext& c) { return *tree >= 0 && c.event.value == *tree; }).within(0.009)))
        .meanwhile(never(on(mac).signal("canFrameDropped").within(0.009)))
        .meanwhile(never(on(mac).signal("canTecChanged").within(0.009)));
}

// A one-shot transmitter must abort and discard the submitted tree exactly once.
inline void requireOneShotFailure(inet::protocoltest::ProtocolTest& test, const char *mac, omnetpp::simtime_t when)
{
    using namespace inet::protocoltest;
    auto tree = std::make_shared<long>(-1);
    test.meanwhile(exactlyTimes(1, on(mac).signal("packetSentToLower")
        .filterEvent([tree](const MatchContext& c) {
            *tree = c.event.treeId;
            return true;
        }).within(0.009)))
        .meanwhile(never(on(mac).signal("canTransmissionConfirmed").within(0.009)))
        .meanwhile(never(on(mac).signal("canPayloadBytesSent").within(0.009)));
    for (auto signal : {"canTxAborted", "canFrameDropped"})
        test.meanwhile(exactlyTimes(1, on(mac).signal(signal).within(0.009)))
            .meanwhile(exactlyTimes(1, on(mac).signal(signal)
                .filterEvent([tree, when](const MatchContext& c) {
                    return *tree >= 0 && c.event.treeId == *tree && c.event.time == when;
                }).within(0.009)));
}
#endif
