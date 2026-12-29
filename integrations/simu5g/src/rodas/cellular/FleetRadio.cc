// SPDX-License-Identifier: LGPL-3.0-or-later
#include "FleetRadio.h"

#include <algorithm>
#include <cmath>
#include <iomanip>
#include <set>
#include <sstream>

namespace inet {

Define_Module(FleetRadio);

namespace {

double linear(double db) { return std::pow(10., db / 10); }
double db(double ratio) { return 10 * std::log10(ratio); }
double draw(std::mt19937& engine) { return (engine() + 0.5) / 4294967296.; }

double errorProbability(double sinr, double midpoint, double scale)
{
    return 1 / (1 + std::exp((db(sinr) - midpoint) / scale));
}

} // namespace

void FleetRadio::initialize()
{
    SimpleModule::initialize();
    int mu = par("numerology");
    if (mu < 0 || mu > 2)
        throw cRuntimeError("Expected PC5 numerology 0, 1 or 2");
    slotsPerMs = 1 << mu;
    period = 100 * slotsPerMs;
    duration = SimTime(1000 / slotsPerMs, SIMTIME_US);
    lag = mu == 2 ? 2 : 1; // TS 38.214 table 8.1.4-1
    processing = 2 * slotsPerMs + 1; // TS 38.214 table 8.1.4-2
    simtime_t deadline = par("packetDelayBudget").doubleValue();
    if (deadline < duration * (processing + 1) || deadline >= SimTime(100, SIMTIME_MS))
        throw cRuntimeError("PC5 delay budget must fit processing and one slot within the 100 ms period");
    budget = deadline.raw() / duration.raw();
    bitmap = par("poolBitmap").stdstringValue();
    channels = par("subchannels");
    overhead = par("bearerOverheadBytes");
    if (bitmap.find('1') == std::string::npos || bitmap.find_first_not_of("01") != std::string::npos ||
        period % bitmap.size() != 0 || channels < 1 || channels > 27 || overhead < 0)
        throw cRuntimeError("Invalid PC5 pool bitmap, subchannel count or overhead");

    // Table 5.1.3.1-1 plus two logistic fits per MCS to the 5G-LENA AWGN
    // curves. See sidelink/fleet.md for block sizes and fitting method.
    switch (par("mcs").intValue()) {
        case 4: coding = {2, 308, 1.67, {1.7398, 0.1582}, {1.8125, 0.0929}}; break;
        case 13: coding = {4, 490, 5.16, {8.2060, 0.1775}, {8.3246, 0.1147}}; break;
        case 21: coding = {6, 616, 17.06, {14.9389, 0.2019}, {14.7752, 0.1437}}; break;
        default: throw cRuntimeError("FleetRadio has BLER fits for MCS 4, 13 and 21");
    }
    capacity.push_back(0);
    for (int width = 1; width <= channels; ++width)
        capacity.push_back(transportBytes(width));

    environment = par("environment").stdstringValue();
    if (environment != "highway" && environment != "urban" && environment != "rural" && environment != "tunnel")
        throw cRuntimeError("Unknown PC5 environment '%s'", environment.c_str());
    seed = par("seed");
    channel.seed(seed);
    sensing.seed(seed ^ 0x9b157ed9U);
    decoder.seed(seed ^ 0xfda213c7U);
    keepProbability = par("keepProbability");
    repeatEnabled = par("blindRepeat");
    repeatLimit = par("repeatCbrLimit");
    threshold = linear(par("rsrpThresholdDbm"));
    busyThreshold = linear(par("busyThresholdDbm"));
    shadowing = par("shadowing");
    fading = par("fading");
    txPower = par("transmitPowerDbm");
    streetWidth = par("streetWidth");
    tunnelLoss = par("tunnelLossDb");
    double frequency = par("frequency");
    if (!(frequency > 0 && streetWidth > 0 && tunnelLoss >= 0 && threshold > 0 &&
          keepProbability >= 0 && keepProbability <= 1 && repeatLimit >= 0 && repeatLimit <= 1))
        throw cRuntimeError("Invalid PC5 channel or reselection settings");
    frequencyLog = std::log10(frequency / 1e9);
    noise = linear(-174 + par("noiseFigureDb").doubleValue()) * 120 * 15000 * slotsPerMs;

    readInputs();
    output.open(par("outputFile").stringValue());
    if (!output)
        throw cRuntimeError("Cannot create PC5 output '%s'", par("outputFile").stringValue());
    output << std::setprecision(10)
           << "seq,attempt,time_ms,slot,subchannel,sinr_db,interferers,status,width,tbs_bytes,cbr,candidates,reason,condition,combined_db,bler\n";
    clock = new cMessage("fleet slot boundary");
    scheduleAt(SIMTIME_ZERO, clock);
}

// TS 38.214 sections 8.1.3.2 and 5.1.3.2. One layer, 14 symbols,
// no feedback, 3 DM-RS symbols, 10 PRBs x 3 symbols for PSCCH.
// The second-stage SCI size is a profile allowance of 144 RE.
int FleetRadio::transportBytes(int width) const
{
    int elements = (12 * 12 - 18) * 10 * width - 360 - 144;
    double bits = elements * coding.modulation * coding.rate / 1024.;
    if (bits <= 3824) {
        static constexpr int sizes[] = {
            24, 32, 40, 48, 56, 64, 72, 80, 88, 96, 104, 112, 120, 128, 136, 144, 152, 160, 168,
            176, 184, 192, 208, 224, 240, 256, 272, 288, 304, 320, 336, 352, 368, 384, 408, 432,
            456, 480, 504, 528, 552, 576, 608, 640, 672, 704, 736, 768, 808, 848, 888, 928, 984,
            1032, 1064, 1128, 1160, 1192, 1224, 1256, 1288, 1320, 1352, 1416, 1480, 1544, 1608,
            1672, 1736, 1800, 1864, 1928, 2024, 2088, 2152, 2216, 2280, 2408, 2472, 2536, 2600,
            2664, 2728, 2792, 2856, 2976, 3104, 3240, 3368, 3496, 3624, 3752, 3824
        };
        int quantum = 1 << std::max(3, std::ilogb(bits) - 6);
        int rounded = std::max(24, int(bits / quantum) * quantum);
        return *std::lower_bound(std::begin(sizes), std::end(sizes), rounded) / 8;
    }
    int quantum = 1 << (std::ilogb(bits - 24) - 5);
    int rounded = std::max(3840, int(std::round((bits - 24) / quantum)) * quantum);
    int blocks = (rounded + 24 + 8423) / 8424; // all supported coding rates exceed 1/4
    return blocks * ((rounded + 24 + 8 * blocks - 1) / (8 * blocks)) - 3;
}

void FleetRadio::readInputs()
{
    std::ifstream mobility(par("mobilityFile").stringValue()), traffic(par("trafficFile").stringValue());
    std::string line;
    if (!std::getline(mobility, line) || !std::getline(traffic, line))
        throw cRuntimeError("Cannot read fleet mobility or traffic header");
    int last = -1;
    while (std::getline(mobility, line)) {
        std::replace(line.begin(), line.end(), ',', ' ');
        std::istringstream input(line);
        int time, id;
        Position position;
        double speed;
        if (!(input >> time >> id >> position.x >> position.y >> speed) || time < last || time < 0 ||
            time % 100 || id < 0 || !snapshots[time * slotsPerMs].emplace(id, position).second)
            throw cRuntimeError("Invalid or repeated fleet position '%s'", line.c_str());
        last = time;
        if (stations.size() <= size_t(id))
            stations.resize(id + 1);
    }
    last = -1;
    std::set<int> sequences;
    while (std::getline(traffic, line)) {
        std::replace(line.begin(), line.end(), ',', ' ');
        std::istringstream input(line);
        int time;
        std::string kind;
        Message message{};
        if (!(input >> time >> message.seq >> message.src >> message.dst >> message.bytes >> kind) ||
            time < last || time < 0 || message.src < 0 || message.dst < 0 || message.src == message.dst ||
            size_t(std::max(message.src, message.dst)) >= stations.size() || message.bytes <= 0 ||
            message.seq <= 0 || !sequences.insert(message.seq).second)
            throw cRuntimeError("Invalid or repeated fleet offer '%s'", line.c_str());
        last = time;
        offers[time * slotsPerMs].push_back(message);
    }
    if (traffic.bad() || mobility.bad() || snapshots.empty())
        throw cRuntimeError("Missing or unreadable fleet input data");
}

void FleetRadio::updateMobility()
{
    auto& snapshot = snapshots[slot];
    for (int id : active)
        if (!snapshot.count(id))
            stations[id].active = false;
    active.clear();
    for (auto& entry : snapshot) {
        int id = entry.first;
        auto& station = stations[id];
        if (!station.active) {
            station = Station{};
            station.active = true;
            station.decisions.seed(unsigned(seed) ^ (0x9e3779b9U * (id + 1)));
            station.missed.assign(period, -1);
            station.loads.resize(period);
            station.reservations.resize(period * channels);
            station.processing.resize(lag);
        }
        station.position = entry.second;
        active.push_back(id);
    }
}

void FleetRadio::handleMessage(cMessage *)
{
    // At a snapshot boundary, close the previous slot using the vehicles
    // that were present at its start. Then admit the next group of offers.
    if (slot >= 0) {
        resolve(scheduled[slot]);
        scheduled.erase(slot);
    }
    ++slot;
    if (slot % period == 0)
        updateMobility();
    auto batch = offers.find(slot);
    if (batch != offers.end())
        for (auto& message : batch->second)
            submit(message);
    if (!scheduled.empty() || (!offers.empty() && slot < offers.rbegin()->first))
        scheduleAfter(duration, clock);
}

// One reservation period of sensing. A missed slot removes all of its
// frequencies. For a wide allocation, any overlap can exclude the candidate.
FleetRadio::Resource FleetRadio::select(Station& station, int begin, int end, int width, int& count)
{
    struct Candidate {
        Resource resource;
        double power;
        bool missed;
    };
    std::vector<Candidate> choices;
    int monitored = 0;
    for (int index = begin; index < end; ++index) {
        if (!enabled(index))
            continue;
        bool missed = station.missed[index % period] == index;
        auto grid = station.reservations.begin() + (index % period) * channels;
        for (int start = 0; start + width <= channels; ++start) {
            double power = *std::max_element(grid + start, grid + start + width);
            choices.push_back({{index, start}, power, missed});
            monitored += !missed;
        }
    }
    count = 0;
    if (choices.empty())
        return {};
    // Step 5a restores the original set when half-duplex exclusion alone
    // breaches the target. Step 7 then relaxes the RSRP limit in 3 dB steps.
    int minimum = (choices.size() + 4) / 5;
    double limit = threshold;
    auto eligible = [&](const Candidate& candidate) {
        return (!candidate.missed || monitored < minimum) && candidate.power <= limit;
    };
    while ((count = std::count_if(choices.begin(), choices.end(), eligible)) < minimum)
        limit *= linear(3);
    int selected = std::uniform_int_distribution<int>(0, count - 1)(station.decisions);
    for (auto& choice : choices)
        if (eligible(choice) && selected-- == 0)
            return choice.resource;
    throw cRuntimeError("Inconsistent PC5 candidate count");
}

void FleetRadio::submit(Message& message)
{
    ++submitted;
    auto& station = stations[message.src];
    if (station.total.monitored)
        message.cbr = double(station.total.busy) / station.total.monitored;
    auto size = std::lower_bound(capacity.begin() + 1, capacity.end(), int64_t(message.bytes) + overhead);
    if (!station.active || station.pendingUntil >= slot || size == capacity.end()) {
        Reception reception;
        reception.reason = !station.active ? "departed" : station.pendingUntil >= slot ? "pending" : "capacity";
        report(message, reception, "dropped");
        return;
    }
    int width = size - capacity.begin();
    int begin = slot + processing, end = slot + budget;
    bool repeat = repeatEnabled && message.cbr <= repeatLimit && begin + 1 < end;
    auto& grant = station.grant;
    bool reuse = grant.first.slot >= begin && grant.first.slot < end && grant.width == width &&
                 repeat == (grant.repeat.slot >= 0) && grant.repeat.slot < end;
    auto newCounter = [&]() { return std::uniform_int_distribution<int>(5, 15)(station.decisions); };
    if (reuse && !grant.remaining) {
        reuse = draw(station.decisions) < keepProbability;
        if (reuse)
            grant.remaining = newCounter();
    }
    if (!reuse) {
        ++selections;
        grant = {};
        grant.width = width;
        grant.remaining = newCounter();
        int last = repeat ? begin + (end - begin) / 2 : end;
        grant.first = select(station, begin, last, width, grant.candidates);
        if (grant.first.slot < 0 && repeat)
            grant.first = select(station, last, end, width, grant.candidates);
        if (grant.first.slot < 0) {
            Reception reception;
            reception.reason = "no_resource";
            report(message, reception, "dropped");
            return;
        }
        if (repeat) {
            int unused;
            grant.repeat = select(station, grant.first.slot + 1, std::min(end, grant.first.slot + 32), width, unused);
        }
    }
    message.grant = grant;
    scheduled[grant.first.slot].push_back(&message);
    station.pendingUntil = grant.first.slot;
    grant.first.slot += period;
    if (grant.repeat.slot >= 0) {
        scheduled[grant.repeat.slot].push_back(&message);
        station.pendingUntil = grant.repeat.slot;
        grant.repeat.slot += period;
    }
    --grant.remaining;
}

// The large-scale state is reciprocal and constant for one mobility sample.
// Cache it lazily, so quiet pairs do not pay for channel updates.
FleetRadio::Link& FleetRadio::path(int source, int receiver)
{
    int low = std::min(source, receiver), high = std::max(source, receiver);
    auto& link = links[(uint64_t(low) << 32) | unsigned(high)];
    int snapshot = slot / period;
    if (link.snapshot == snapshot)
        return link;
    auto a = stations[low].position, b = stations[high].position;
    double dx = std::abs(a.x - b.x), dy = std::abs(a.y - b.y);
    double d = std::max(1., std::hypot(dx, dy)), logD = std::log10(d);
    bool urban = environment == "urban";
    double pLos = urban ? 1.05 * std::exp(-0.0114 * d) :
                  d <= 475 ? 2.1013e-6 * d * d - 0.002 * d + 1.0193 : 0.54 - 0.001 * (d - 475);
    if (link.snapshot < 0) {
        link.quantile = draw(channel);
        link.blockage = gaussian(channel);
        link.shadow = gaussian(channel);
    }
    else if (shadowing) {
        double travel = std::hypot(a.x - link.a.x, a.y - link.a.y) + std::hypot(b.x - link.b.x, b.y - link.b.y);
        double rho = std::exp(-travel / 10);
        link.shadow = rho * link.shadow + std::sqrt(1 - rho * rho) * gaussian(channel);
    }
    link.a = a;
    link.b = b;
    link.snapshot = snapshot;
    link.condition = urban && std::min(dx, dy) > streetWidth ? NLOS : link.quantile < pLos ? LOS : NLOSV;

    // TR 37.885 tables 6.2-1 and 6.2.1-1, with equal antenna and
    // blocker heights (case 3). The lognormal moments are specified in dB.
    double loss = urban ? 38.77 + 16.7 * logD + 18.2 * frequencyLog : 32.4 + 20 * (logD + frequencyLog);
    if (link.condition == NLOS)
        loss = 36.85 + 30 * logD + 18.9 * frequencyLog;
    else if (link.condition == NLOSV) {
        double mean = 5 + std::max(0., 15 * logD - 41);
        double variance = std::log1p(16 / (mean * mean));
        loss += mean * std::exp(std::sqrt(variance) * link.blockage - variance / 2);
    }
    if (shadowing)
        loss += (link.condition == NLOS ? 4 : 3) * link.shadow;
    if (environment == "tunnel")
        loss += tunnelLoss;
    link.power = linear(txPower - loss);
    return link;
}

double FleetRadio::fadingGain(Condition condition)
{
    if (!fading)
        return 1;
    if (condition != LOS)
        return -std::log(draw(channel)); // unit-mean Rayleigh power
    double k = environment == "urban" ? linear(3.48) : linear(9);
    double i = gaussian(channel) + std::sqrt(2 * k), q = gaussian(channel);
    return (i * i + q * q) / (2 * (1 + k));
}

void FleetRadio::decodeAttempt(Message& message, Reception& reception, bool control, double sinr)
{
    if (!control)
        reception.reason = "sci1";
    else if (draw(decoder) < errorProbability(sinr, -5, 0.7))
        reception.reason = "sci2";
    else {
        message.combined += sinr;
        auto fit = capacity[message.grant.width] * 8 <= 3824 ? coding.small : coding.large;
        reception.bler = errorProbability(message.combined, fit.midpoint, fit.scale);
        reception.reason = draw(decoder) < reception.bler ? "data" : "decoded";
    }
}

void FleetRadio::resolve(const std::vector<Message *>& attempts)
{
    std::vector<Message *> air;
    std::vector<bool> transmitting(stations.size());
    for (auto *message : attempts) {
        if (stations[message->src].active) {
            transmitting[message->src] = true;
            air.push_back(message);
            ++transmitted;
        }
        else if (!message->delivered && (slot != message->grant.first.slot || message->grant.repeat.slot < 0))
            report(*message, Reception{"departed"}, "dropped");
    }

    std::vector<Reception> results(air.size());
    std::vector<double> power(air.size() * channels), total(channels);
    for (size_t i = 0; i < air.size(); ++i) {
        auto allocation = resource(*air[i], slot);
        for (auto *other : air) {
            int start = resource(*other, slot).start;
            if (other != air[i] && start < allocation.start + air[i]->grant.width &&
                allocation.start < start + other->grant.width)
                ++results[i].interferers;
        }
        if (transmitting[air[i]->dst])
            results[i].reason = "half_duplex";
    }

    for (int id : active) {
        auto& station = stations[id];
        auto& load = station.loads[slot % period];
        station.total.monitored -= load.monitored;
        station.total.busy -= load.busy;
        load = {};
        // A decoded announcement becomes usable after the sensing lag.
        // No slot more than one period ahead can yet have been advertised.
        auto current = station.reservations.begin() + (slot % period) * channels;
        std::fill_n(current, channels, 0.);
        auto& pending = station.processing[slot % lag];
        for (auto& entry : pending) {
            if (entry.slot <= slot)
                continue;
            auto grid = station.reservations.begin() + (entry.slot % period) * channels;
            for (int c = entry.start; c < entry.start + entry.width; ++c)
                grid[c] = std::max(grid[c], entry.power);
        }
        pending.clear();
        if (!enabled(slot))
            continue;
        if (transmitting[id]) {
            station.missed[slot % period] = slot + period;
            continue;
        }
        load.monitored = channels;
        station.total.monitored += channels;
        if (air.empty())
            continue;

        // Draw each received signal once. Reuse those powers as interference,
        // sensed energy and desired signal so the slot is order independent.
        std::fill(total.begin(), total.end(), noise);
        for (size_t i = 0; i < air.size(); ++i) {
            auto& message = *air[i];
            auto& link = path(message.src, id);
            int start = resource(message, slot).start;
            if (id == message.dst)
                results[i].condition = link.condition == LOS ? "LOS" : link.condition == NLOSV ? "NLOSv" : "NLOS";
            for (int c = start; c < start + message.grant.width; ++c) {
                double value = link.power * fadingGain(link.condition) / message.grant.width;
                power[i * channels + c] = value;
                total[c] += value;
            }
        }
        for (double value : total)
            load.busy += value > busyThreshold;
        station.total.busy += load.busy;

        for (size_t i = 0; i < air.size(); ++i) {
            auto& message = *air[i];
            auto allocation = resource(message, slot);
            int start = allocation.start;
            int width = message.grant.width;
            auto ratio = [&](int c) {
                double signal = power[i * channels + c];
                return signal / std::max(noise, total[c] - signal);
            };
            bool control = draw(sensing) >= errorProbability(ratio(start), -9, 0.6);
            if (control) {
                double rsrp = power[i * channels + start] / 120;
                if (message.grant.remaining > 1)
                    pending.push_back({slot + period, start, width, rsrp});
                if (message.grant.repeat.slot > slot)
                    pending.push_back({message.grant.repeat.slot, message.grant.repeat.start, width, rsrp});
            }
            if (id == message.dst) {
                // Exponential effective SINR mapping with an offset for
                // numerical stability even on short unobstructed links.
                double worst = ratio(start);
                for (int c = start + 1; c < start + width; ++c)
                    worst = std::min(worst, ratio(c));
                double sum = 0;
                for (int c = start; c < start + width; ++c)
                    sum += std::exp((worst - ratio(c)) / coding.beta);
                results[i].sinr = worst - coding.beta * std::log(sum / width);
                decodeAttempt(message, results[i], control, results[i].sinr);
            }
        }
    }

    for (size_t i = 0; i < air.size(); ++i) {
        auto& message = *air[i];
        if (message.delivered)
            report(message, results[i], "duplicate");
        else if (std::string(results[i].reason) == "decoded") {
            message.delivered = true;
            ++delivered;
            report(message, results[i], "delivered");
        }
        else
            report(message, results[i], message.grant.repeat.slot > slot ? "retry" : "lost");
    }
}

void FleetRadio::report(Message& message, const Reception& reception, const char *status)
{
    bool skipped = std::string(status) == "dropped";
    if (skipped)
        ++dropped;
    auto allocation = skipped ? Resource{} : resource(message, slot);
    int number = skipped ? 0 : slot == message.grant.first.slot ? 1 : 2;
    output << message.seq << ',' << number << ',' << simTime().dbl() * 1000 << ','
           << allocation.slot << ',' << allocation.start << ',';
    if (reception.sinr > 0)
        output << db(reception.sinr);
    output << ',' << reception.interferers << ',' << status << ',' << message.grant.width << ','
           << capacity[message.grant.width] << ',' << message.cbr << ',' << message.grant.candidates
           << ',' << reception.reason << ',' << reception.condition << ',';
    if (reception.bler >= 0)
        output << db(message.combined);
    output << ',';
    if (reception.bler >= 0)
        output << reception.bler;
    output << '\n';
}

void FleetRadio::finish()
{
    output.close();
    if (!output)
        throw cRuntimeError("Failed to write PC5 trace");
    if (clock->isScheduled())
        throw cRuntimeError("Simulation ended with unfinished fleet traffic");
    recordScalar("offered", submitted);
    recordScalar("transmissions", transmitted);
    recordScalar("selections", selections);
    recordScalar("delivered", delivered);
    recordScalar("dropped", dropped);
    SimpleModule::finish();
}

} // namespace inet
