// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once

#include <cstdint>
#include <vector>
#include <omnetpp.h>

namespace inet::can {

// R24-11 CanNm §7.6 and UdpNm §7.9. This channel uses a fixed eight-byte
// layout, one cluster byte and no user data. A negative ID selects the demo.
struct NmPdu {
    int nodeId = -1;
    uint8_t clusters = 0;
    bool detectNodes = false;
    bool activeWakeup = false;
    bool repeatRequest = false;
    bool coordinatorReady = false;

    void configure(omnetpp::cModule& module)
    {
        auto id = module.par("nmNodeId").intValue();
        auto mask = module.par("nmClusters").intValue();
        detectNodes = module.par("nodeDetection").boolValue();
        if (id < -1 || id > 255 || mask < 0 || mask > 255 ||
            (id == -1 && (mask || detectNodes)) ||
            (!detectNodes && module.par("repeatRequestAt").doubleValue() >= 0))
            throw omnetpp::cRuntimeError("Invalid NM node, cluster mask or repeat request configuration");
        nodeId = id;
        clusters = mask;
    }

    bool enabled() const { return nodeId >= 0; }

    std::vector<uint8_t> encode() const
    {
        uint8_t control = (clusters ? 0x40 : 0) | (activeWakeup ? 0x10 : 0) | (repeatRequest ? 1 : 0) | (coordinatorReady ? 0x08 : 0);
        return {uint8_t(nodeId), control, clusters, 0, 0, 0, 0, 0};
    }

    // Model an available PN filter with AllNmMessagesKeepAwake disabled.
    // The local cluster mask also represents the simulated Nm relevance decision.
    bool relevant(const std::vector<uint8_t>& bytes) const
    {
        return bytes.size() == 8 && (!clusters || ((bytes[1] & 0x40) && (bytes[2] & clusters)));
    }
};

} // namespace inet::can
