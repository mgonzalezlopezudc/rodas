// SPDX-License-Identifier: LGPL-3.0-or-later
#include <array>
#include <map>
#include <memory>
#include <vector>

#include "inet/common/ModuleAccess.h"
#include "inet/common/SimpleModule.h"
#include "inet/common/packet/Packet.h"
#include "rodas/mobility/sumo/SumoMobility.h"

namespace inet::automotive {

// A deterministic resource-selection experiment, not a radio link budget.
// Resource 2*k+f denotes subchannel f in the (k+1)th future millisecond.
class SidelinkPool : public SimpleModule
{
    enum Station { SOURCE, COMPETITOR, DESTINATION };
    enum Outcome { DELIVERED, OVERLAP, HALF_DUPLEX, OUT_OF_RANGE };
    static constexpr int PERIOD = 100;
    struct StationState {
        int resource = -1;
        int remaining = 0;
        int64_t previousRelease = -1;
        // Last decoded reservation per resource, indexed by future slot and frequency.
        std::map<int64_t, int> sensed;
    };
    struct Transmission {
        int station, frequency;
        std::unique_ptr<Packet> packet;
    };
    std::array<StationState, 3> state;
    std::array<opp_component_ptr<cModule>, 3> stations;
    opp_component_ptr<SumoMobility> sourceMobility, destinationMobility;
    std::map<int64_t, std::vector<Transmission>> grid;
    cMessage *endSlot = nullptr;

    void initialize() override
    {
        SimpleModule::initialize();
        stations[SOURCE] = getModuleFromPar<cModule>(par("source"), this);
        stations[COMPETITOR] = getModuleFromPar<cModule>(par("competitor"), this);
        stations[DESTINATION] = getModuleFromPar<cModule>(par("destination"), this);
        sourceMobility = getModuleFromPar<SumoMobility>(par("sourceMobility"), this);
        destinationMobility = getModuleFromPar<SumoMobility>(par("destinationMobility"), this);
        if (par("decodeRange").doubleValue() <= 0 || par("preference").intValue() < 0 ||
                par("preference").intValue() >= 8 || par("rivalPreference").intValue() < 0 ||
                par("rivalPreference").intValue() >= 8)
            throw cRuntimeError("Invalid sidelink range or candidate preference");
        endSlot = new cMessage("sidelinkSlotEnd");
        endSlot->setSchedulingPriority(-1);
    }

    int select(int station, int64_t now)
    {
        auto& user = state[station];
        if (user.previousRelease >= 0 && now - user.previousRelease != PERIOD)
            throw cRuntimeError("This sidelink pool requires one release every 100 ms per station");
        user.previousRelease = now;
        while (!user.sensed.empty() && user.sensed.begin()->first < now)
            user.sensed.erase(user.sensed.begin());
        if (!user.remaining) {
            std::vector<int> candidates;
            int start = par(station == SOURCE ? "preference" : "rivalPreference");
            for (int i = 0; i < 8; ++i) {
                int candidate = (start + i) % 8;
                auto it = user.sensed.find(now + 1 + candidate / 2);
                if (it == user.sensed.end() || !(it->second & (1 << (candidate % 2))))
                    candidates.push_back(candidate);
            }
            if (candidates.empty())
                throw cRuntimeError("Sidelink selection window exhausted");
            user.resource = candidates.at(par("randomSelection").boolValue() ? intuniform(0, candidates.size() - 1) : 0);
            user.remaining = 5;
            if (station == SOURCE)
                emit(registerSignal("reservation"), long(user.resource));
        }
        --user.remaining;
        return user.resource;
    }

    void resolve()
    {
        auto first = grid.begin();
        auto& transmissions = first->second;
        std::array<bool, 3> busy{};
        int counts[2] = {};
        for (auto& tx : transmissions) {
            busy[tx.station] = true;
            ++counts[tx.frequency];
        }
        for (auto& tx : transmissions) {
            bool collision = counts[tx.frequency] > 1;
            // A station learns only from previous decodable transmissions.
            // Hidden peers can still interfere at the destination.
            if (!collision)
                for (int i = 0; i < 3; ++i) {
                    if (busy[i] || (par("hidden").boolValue() && i != DESTINATION && tx.station != DESTINATION))
                        continue;
                    state[i].sensed[first->first + PERIOD] |= 1 << tx.frequency;
                }
            if (tx.station != SOURCE)
                continue;
            double range = sourceMobility->getCurrentPosition().distance(destinationMobility->getCurrentPosition());
            auto result = busy[DESTINATION] ? HALF_DUPLEX : collision ? OVERLAP :
                          range > par("decodeRange").doubleValue() ? OUT_OF_RANGE : DELIVERED;
            emit(registerSignal("range"), range);
            emit(registerSignal("overlap"), long(collision));
            emit(registerSignal("outcome"), long(result));
            if (result == DELIVERED)
                sendDirect(tx.packet.release(), stations[DESTINATION], "sidelinkIn");
        }
        grid.erase(first);
    }

    void handleMessage(cMessage *msg) override
    {
        if (msg == endSlot)
            resolve();
        else {
            std::unique_ptr<Packet> packet(check_and_cast<Packet *>(msg));
            int station = 0;
            while (station < 3 && msg->getSenderModule() != stations[station].get())
                ++station;
            auto now = simTime().inUnit(SIMTIME_MS);
            if (station == 3 || simTime() != SimTime(now, SIMTIME_MS) || packet->getDataLength() > B(128))
                throw cRuntimeError("Expected a configured sidelink station, aligned release and at most 128 bytes");
            int resource = select(station, now);
            grid[now + 1 + resource / 2].push_back({station, resource % 2, std::move(packet)});
            emit(registerSignal(station == SOURCE ? "resource" : "otherResource"), long(resource));
        }
        if (!grid.empty())
            rescheduleAt(SimTime(grid.begin()->first + 1, SIMTIME_MS), endSlot);
    }

  public:
    ~SidelinkPool() override { cancelAndDelete(endSlot); }
};

Define_Module(SidelinkPool);

} // namespace inet::automotive
