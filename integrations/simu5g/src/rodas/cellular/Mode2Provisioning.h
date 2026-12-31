// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once

#include <map>
#include <optional>
#include <set>
#include <sstream>
#include <string>

#include "Mode2Rrc.h"

namespace inet {

// One sidelink frequency. A serving-cell report supplies the network
// identity and scope for encoded messages. Plain scans use decoded slices.
class Mode2Provisioning
{
    bool advertised = false;
    bool covered = false;
    int provider = 0;
    int valueTag = -1;
    int lastSegment = -1;
    std::map<int, std::string> segments;
    Mode2Rrc::Pools common;
    enum class State { Idle, Inactive, Establishing, Resuming, Connected };
    State state = State::Idle;
    bool sensingAvailable = true;
    bool ueSelected = false;
    std::string dedicated;
    std::string network;
    int area = -1;
    omnetpp::simtime_t firstSegment;

    // One complete SIB12 is retained across loss. Partial assemblies
    // always belong to a single provider, even within the same SI area.
    struct Stored {
        std::string network;
        int area, cell, tag;
        Mode2Rrc::Pools pools;
        omnetpp::simtime_t confirmed;
    };
    std::optional<Stored> stored;

    void clearSegments()
    {
        lastSegment = -1;
        segments.clear();
    }

    void scan(std::istringstream& input, double frequency, bool serving, omnetpp::simtime_t now)
    {
        std::string plmn;
        int scope = -1;
        if (serving && (!(input >> plmn >> scope) || plmn.size() < 5 || plmn.size() > 6
            || plmn.find_first_not_of("0123456789") != std::string::npos || scope < -1 || scope > 0xffffff))
            throw omnetpp::cRuntimeError("Invalid Mode 2 PLMN or system information area");
        int selected = 0, tag = -1;
        bool onCarrier = false;
        covered = false;
        advertised = false;
        std::set<int> cells;
        while (!(input >> std::ws).eof()) {
            int id, version;
            double carrier, level, quality, target;
            if (!(input >> id >> carrier >> level >> quality >> target >> version)
                || id <= 0 || !cells.insert(id).second || carrier <= 0 || target < 0
                || version < 0 || version > 31)
                throw omnetpp::cRuntimeError("Invalid Mode 2 cell observation");
            const bool local = carrier == frequency;
            const bool suitable = level > 0 && quality > 0;
            covered |= local && suitable;
            if (target != frequency)
                continue;
            // Detection bars fallback even if the cell fails the S criterion.
            advertised = true;
            if (suitable && (!selected || (local && !onCarrier))) {
                selected = id;
                tag = version;
                onCarrier = local;
            }
        }
        if (serving && (cells.size() != 1 || !selected || !onCarrier))
            throw omnetpp::cRuntimeError("Expected one suitable Mode 2 serving cell on the target carrier");
        if (provider != selected || network != plmn) {
            dedicated.clear();
            ueSelected = false;
            state = State::Idle;
            sensingAvailable = true;
        }
        if (provider != selected || valueTag != tag || network != plmn || area != scope) {
            network = plmn;
            area = scope;
            provider = selected;
            valueTag = tag;
            clearSegments();
            common = {};
        }
        if (serving && stored && stored->network == network && stored->area == area
            && (area >= 0 || provider == stored->cell) && valueTag == stored->tag) {
            common = stored->pools;
            stored->confirmed = now;
            clearSegments();
        }
        else if (serving)
            common = {};
    }

    void segment(std::istringstream& input, bool encoded, omnetpp::simtime_t now)
    {
        int id, tag, index, last;
        std::string bits, extra;
        if (encoded != !network.empty() || !(input >> id >> tag) || id <= 0 || tag < 0 || tag > 31)
            throw omnetpp::cRuntimeError("Invalid Mode 2 pool segment context");
        if (encoded) {
            if (!(input >> bits) || (input >> extra))
                throw omnetpp::cRuntimeError("Expected a Mode 2 SIB12 segment");
            bits = Mode2Rrc(bits).segment(index, last);
        }
        else if (!(input >> index >> last >> bits) || (input >> extra) || index < 0 || index > 63
            || (last != 0 && last != 1) || bits.size() > 160 || bits.find_first_not_of("01") != std::string::npos)
            throw omnetpp::cRuntimeError("Invalid Mode 2 pool segment");
        if (id != provider || tag != valueTag)
            return;
        if (segments.empty())
            firstSegment = now;
        if ((lastSegment >= 0 && (index > lastSegment || last != (index == lastSegment)))
            || (last && !segments.empty() && segments.rbegin()->first > index)
            || (segments.count(index) && (segments.at(index) != bits || last != (index == lastSegment))))
            throw omnetpp::cRuntimeError("Conflicting Mode 2 pool segment");
        if (last)
            lastSegment = index;
        segments[index] = bits;
        if (lastSegment < 0 || int(segments.size()) != lastSegment + 1)
            return;
        std::string payload;
        for (const auto& entry : segments)
            payload += entry.second;
        common = encoded ? Mode2Rrc(payload).common() : Mode2Rrc::Pools{payload, {}, {}};
        if (encoded) {
            stored = Stored{network, area, provider, valueTag, common, now};
            clearSegments();
        }
        if (common.normal.size() < 10 || common.normal.size() > 160 || common.normal.find('1') == std::string::npos)
            throw omnetpp::cRuntimeError("Invalid assembled Mode 2 time bitmap");
    }

  public:
    void observe(const std::string& event, double frequency, omnetpp::simtime_t now, bool compatibleGrid)
    {
        std::istringstream input(event);
        std::string action;
        input >> action;
        // At femtosecond resolution three hours exceeds SimTime's range.
        // Convert elapsed time to whole seconds before comparing.
        constexpr int lifetimeSeconds = 3 * 3600;
        // Expiry limits reuse at the next serving-cell validity check.
        // An unrelated segment or dedicated message cannot revoke the
        // currently applied map just because the cache entry aged out.
        if (stored && (now - stored->confirmed).inUnit(omnetpp::SIMTIME_S) >= lifetimeSeconds)
            stored.reset();
        if (!segments.empty() && (now - firstSegment).inUnit(omnetpp::SIMTIME_S) >= lifetimeSeconds)
            clearSegments();
        if (action == "serving" && !compatibleGrid)
            throw omnetpp::cRuntimeError("Mode 2 RRC needs the 15 kHz two-subchannel grid at RB zero");
        if (action == "scan" || action == "serving")
            scan(input, frequency, action == "serving", now);
        else if (action == "segment" || action == "sib12")
            segment(input, action == "sib12", now);
        else if (action == "rrc") {
            int id;
            std::string message, extra;
            if (network.empty() || !(input >> id >> message) || (input >> extra) || id != provider)
                throw omnetpp::cRuntimeError("Expected Mode 2 RRC from the serving cell");
            dedicated = Mode2Rrc(message).dedicated(ueSelected);
            state = State::Connected;
        }
        else if (action == "connection" || action == "sensing") {
            std::string value, extra;
            if (network.empty() || !(input >> value) || (input >> extra))
                throw omnetpp::cRuntimeError("Expected one Mode 2 serving-cell state update");
            if (action == "sensing") {
                if (value != "available" && value != "unavailable")
                    throw omnetpp::cRuntimeError("Unknown Mode 2 sensing status");
                sensingAvailable = value == "available";
            }
            else if (value == "establish" && state == State::Idle)
                state = State::Establishing;
            else if (value == "resume" && state == State::Inactive)
                state = State::Resuming;
            else if (value == "reject" && (state == State::Establishing || state == State::Resuming))
                state = state == State::Resuming ? State::Inactive : State::Idle;
            else if ((value == "release" || value == "suspend") && state == State::Connected) {
                state = value == "release" ? State::Idle : State::Inactive;
                dedicated.clear();
                ueSelected = false;
            }
            else
                throw omnetpp::cRuntimeError("Invalid Mode 2 connection transition");
        }
        else
            throw omnetpp::cRuntimeError("Unknown Mode 2 network observation");
    }

    bool inCoverage() const { return covered; }
    int cell() const { return provider; }
    int tag() const { return valueTag; }
    const char *connection() const
    {
        switch (state) {
            case State::Idle: return "idle";
            case State::Inactive: return "inactive";
            case State::Establishing: return "establishing";
            case State::Resuming: return "resuming";
            case State::Connected: return "connected";
        }
        throw omnetpp::cRuntimeError("Unknown Mode 2 connection state");
    }

    bool exceptional() const
    {
        return !sensingAvailable && !common.exceptional.empty() && (!hasDedicated() || ueSelected);
    }
    const std::string& receiveBitmap() const { return common.receive; }
    bool blocked() const
    {
        return (bitmap().empty() && (covered || advertised)) || (!sensingAvailable && !exceptional());
    }
    bool hasDedicated() const { return !dedicated.empty(); }
    const std::string& bitmap() const
    {
        if (exceptional())
            return common.exceptional;
        return hasDedicated() ? dedicated : common.normal;
    }
};

} // namespace inet
