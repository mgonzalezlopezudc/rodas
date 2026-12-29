// SPDX-License-Identifier: LGPL-3.0-or-later
#ifndef __RODAS_FLEETRADIO_H
#define __RODAS_FLEETRADIO_H

#include <fstream>
#include <map>
#include <random>
#include <unordered_map>
#include <vector>

#include "inet/common/SimpleModule.h"

namespace inet {

class FleetRadio : public SimpleModule
{
    struct Position {
        double x, y;
    };
    struct Resource {
        int slot = -1;
        int start = -1;
    };
    struct Grant {
        Resource first, repeat;
        int width = 0;
        int remaining = 0;
        int candidates = 0;
    };
    struct Message {
        int seq, src, dst, bytes;
        Grant grant;
        double cbr = 0;
        double combined = 0;
        bool delivered = false;
    };
    struct Measurement {
        int busy = 0;
        int monitored = 0;
    };
    struct Announcement {
        int slot, start, width;
        double power;
    };
    struct Station {
        bool active = false;
        Position position;
        std::mt19937 decisions;
        Grant grant;
        int pendingUntil = -1;
        std::vector<int> missed;
        std::vector<Measurement> loads;
        Measurement total;
        // Highest received power per RE on each announced future resource.
        std::vector<double> reservations;
        std::vector<std::vector<Announcement>> processing;
    };
    enum Condition { LOS, NLOSV, NLOS };
    struct Link {
        int snapshot = -1;
        Position a, b;
        double quantile, blockage, shadow;
        Condition condition;
        double power;
    };
    struct Reception {
        const char *reason = "absent";
        const char *condition = "";
        double sinr = 0;
        double bler = -1;
        int interferers = 0;
    };
    struct Curve {
        double midpoint, scale;
    };
    struct Coding {
        int modulation, rate;
        double beta;
        Curve small, large;
    };

    std::map<int, std::map<int, Position>> snapshots;
    std::map<int, std::vector<Message>> offers;
    std::map<int, std::vector<Message *>> scheduled;
    std::vector<Station> stations;
    std::vector<int> active;
    std::unordered_map<uint64_t, Link> links;
    std::vector<int> capacity;
    std::ofstream output;
    std::mt19937 channel, sensing, decoder;
    std::normal_distribution<double> gaussian;
    cMessage *clock = nullptr;
    simtime_t duration;
    int slot = -1;
    int slotsPerMs, period, processing, lag, budget, channels, overhead, seed;
    int submitted = 0, transmitted = 0, delivered = 0, dropped = 0, selections = 0;
    bool repeatEnabled, shadowing, fading;
    std::string bitmap, environment;
    double threshold, keepProbability, repeatLimit, busyThreshold, noise;
    double txPower, frequencyLog, streetWidth, tunnelLoss;
    Coding coding;

    void initialize() override;
    void handleMessage(cMessage *message) override;
    void finish() override;
    void readInputs();
    void updateMobility();
    void submit(Message& message);
    Resource select(Station& station, int begin, int end, int width, int& count);
    void resolve(const std::vector<Message *>& attempts);
    Link& path(int source, int receiver);
    double fadingGain(Condition condition);
    void decodeAttempt(Message& message, Reception& reception, bool control, double sinr);
    void report(Message& message, const Reception& reception, const char *status);
    int transportBytes(int width) const;
    bool enabled(int index) const { return bitmap[index % bitmap.size()] == '1'; }
    static Resource resource(const Message& message, int index)
    {
        return index == message.grant.first.slot ? message.grant.first : message.grant.repeat;
    }

  public:
    ~FleetRadio() override { cancelAndDelete(clock); }
};

} // namespace inet

#endif
