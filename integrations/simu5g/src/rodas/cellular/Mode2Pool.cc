// SPDX-License-Identifier: LGPL-3.0-or-later
#include <algorithm>
#include <array>
#include <cmath>
#include <deque>
#include <limits>
#include <map>
#include <memory>
#include <optional>
#include <sstream>
#include <string>
#include <vector>

#include "inet/common/ModuleAccess.h"
#include "inet/common/SimpleModule.h"
#include "inet/common/packet/Packet.h"
#include "inet/mobility/contract/IMobility.h"

namespace inet {

class Mode2Pool : public SimpleModule
{
    using Slot = int64_t;
    static constexpr int CYCLE_SLOTS = 10240; // DFN cycle at 15 kHz, one millisecond per slot.
    static constexpr int SUBCHANNEL_SUBCARRIERS = 120;
    enum Station { SOURCE, COMPETITOR, DESTINATION, STATION_COUNT };
    enum FeedbackResult { DTX = -1, NACK = 0, ACK = 1 };

    struct Resource {
        Slot logical;
        int subchannel;

        bool operator==(const Resource& other) const
        {
            return logical == other.logical && subchannel == other.subchannel;
        }
    };
    struct Observation {
        Slot physical;
        Resource resource;
        int priority;
        double rsrpDbm;
    };
    struct Grant {
        Resource next;
        int remaining;
    };
    struct StationState {
        opp_component_ptr<cModule> denm;
        opp_component_ptr<IMobility> mobility;
        int priority;
        int preference;
        std::deque<Slot> missed;
        std::deque<Observation> observations;
        std::optional<Grant> grant;
        bool pending = false;
    };
    struct Transport {
        std::unique_ptr<Packet> packet;
        int sender;
        simtime_t deadline;
        bool delivered = false;
        double combinedSinr = 0;
    };
    struct Attempt {
        std::shared_ptr<Transport> transport;
        int subchannel;
        int number;
    };
    struct Feedback {
        Attempt attempt;
        int receiver;
        FeedbackResult response;
    };
    struct SlotWork {
        std::vector<Attempt> data;
        std::vector<Feedback> feedback;
    };
    struct Candidate {
        Resource resource;
        bool missed;
        double thresholdExcess;
    };

    std::array<StationState, STATION_COUNT> stations;
    std::array<int, CYCLE_SLOTS> logicalIndices;
    std::vector<int> physicalIndices;
    std::array<double, 64> thresholdsDbm;
    std::map<Slot, SlotWork> work;
    cMessage *slotEnd = nullptr;
    int reservationMs, reservationSlots, sensingSlots, sensingProcessingSlots;
    int subchannels, selectionStart, selectionEnd, selectionWindowMin, retainedPercent, counterOverride;
    int feedbackPeriod, feedbackMinGap, maxRetransmissions, maxPayloadBytes;
    double frequency, txPowerDbm, noisePower, controlThreshold, secondStageThreshold, dataThreshold;
    double feedbackThreshold, keepProbability, sourceCompetitorLoss;
    bool feedbackEnabled;
    simtime_t packetDelayBudget;
    simsignal_t attemptsSignal, transmissionSlotSignal, controlSignal, secondStageSignal, dataSignal;
    simsignal_t deliveredSignal, retransmissionsSignal, droppedSignal, feedbackSignal;
    simsignal_t overlapSignal, sinrSignal;

    void initialize() override;
    void handleMessage(cMessage *message) override;

    void configurePool();
    void configureThresholds();
    void submit(Packet *packet);
    void resolve(Slot physical, const SlotWork& slot);
    void resolveData(Slot physical, const SlotWork& slot,
                     const std::array<bool, STATION_COUNT>& busy);
    void resolveFeedback(Slot physical, const SlotWork& slot,
                         const std::array<bool, STATION_COUNT>& busy,
                         const std::array<bool, STATION_COUNT>& dataTransmitters);
    void scheduleNextSlot();
    void scheduleAttempt(const std::shared_ptr<Transport>& transport, Resource resource, int number);
    void deliver(Transport& transport, int receiver, Slot physical);
    void finishTransport(const Transport& transport);
    void pruneSensing(StationState& station, Slot now);
    std::vector<Resource> candidates(int sender, Slot now, simtime_t deadline,
                                     int repetitions, bool evaluateGrant);
    std::optional<Resource> select(int sender, Slot now, simtime_t deadline, bool initial);
    double range(int sender, int receiver) const;
    double receivedPowerDbm(int sender, int receiver, double distance) const;
    int newCounter();
    Slot logical(Slot physical) const;
    Slot physical(Slot logical) const;
    Slot feedbackSlot(Slot dataLogical) const;
    int target(int sender) const { return sender == DESTINATION ? SOURCE : DESTINATION; }

    static double linear(double decibels) { return std::pow(10.0, decibels / 10); }
    static double decibels(double ratio) { return 10 * std::log10(ratio); }
    static simtime_t timeOf(Slot slot) { return SimTime(slot, SIMTIME_MS); }
    static const char *role(int station);

  public:
    ~Mode2Pool() override { cancelAndDelete(slotEnd); }
};

Define_Module(Mode2Pool);

const char *Mode2Pool::role(int station)
{
    static constexpr const char *names[] = {"source", "competitor", "destination"};
    return names[station];
}

void Mode2Pool::initialize()
{
    SimpleModule::initialize();
    for (int i = 0; i < STATION_COUNT; ++i) {
        auto& station = stations[i];
        const std::string name = role(i);
        station.denm = getModuleFromPar<cModule>(par(name.c_str()), this);
        station.mobility = getModuleFromPar<IMobility>(par((name + "Mobility").c_str()), this);
        station.priority = par((name + "Priority").c_str());
        station.preference = par((name + "Preference").c_str());
        if (station.priority < 1 || station.priority > 8 || station.preference < -1)
            throw cRuntimeError("Invalid Mode 2 priority or preference for %s", name.c_str());
        for (int previous = 0; previous < i; ++previous)
            if (station.denm.get() == stations[previous].denm.get())
                throw cRuntimeError("Mode 2 requires distinct DENM modules");
    }

    auto sensingWindow = SimTime(par("sensingWindow").doubleValue());
    auto reservationPeriod = SimTime(par("reservationPeriod").doubleValue());
    sensingSlots = sensingWindow.inUnit(SIMTIME_MS);
    reservationMs = reservationPeriod.inUnit(SIMTIME_MS);
    packetDelayBudget = par("packetDelayBudget").doubleValue();
    sensingProcessingSlots = par("sensingProcessingSlots");
    subchannels = par("subchannels");
    selectionStart = par("selectionStartSlots");
    selectionEnd = par("selectionEndSlots");
    selectionWindowMin = par("selectionWindowMinSlots");
    // TS 38.331 SL-SelectionWindowConfig-r16, one priority-independent value at 15 kHz.
    if (selectionWindowMin != 0 && selectionWindowMin != 1 && selectionWindowMin != 5 &&
        selectionWindowMin != 10 && selectionWindowMin != 20)
        throw cRuntimeError("Expected selectionWindowMinSlots of 0, 1, 5, 10 or 20");
    retainedPercent = par("retainedPercent");
    counterOverride = par("reselectionCounter");
    keepProbability = par("keepProbability");
    feedbackEnabled = par("feedbackEnabled");
    feedbackPeriod = par("feedbackPeriodSlots");
    feedbackMinGap = par("feedbackMinGapSlots");
    maxRetransmissions = par("maxRetransmissions");
    frequency = par("frequency");
    txPowerDbm = par("transmitPowerDbm");
    noisePower = linear(par("noisePowerDbm"));
    controlThreshold = linear(par("controlSinrDb"));
    secondStageThreshold = linear(par("secondStageSinrDb"));
    dataThreshold = linear(par("dataSinrDb"));
    feedbackThreshold = linear(par("feedbackSinrDb"));
    sourceCompetitorLoss = par("hiddenCompetitor").boolValue() ? par("hiddenAttenuationDb").doubleValue() : 0;
    const int block = par("transportBlockBytes");
    const int overhead = par("bearerOverheadBytes");
    maxPayloadBytes = block - overhead;

    if (sensingWindow != timeOf(sensingSlots) || (sensingSlots != 100 && sensingSlots != 1100)
        || reservationPeriod != timeOf(reservationMs) || reservationMs < 100 || reservationMs > 1000
        || reservationMs % 100 != 0 || sensingProcessingSlots < 1 || sensingProcessingSlots >= sensingSlots
        || selectionStart < 1 || selectionStart > 3 || selectionEnd < selectionStart
        || packetDelayBudget <= timeOf(selectionStart) || packetDelayBudget >= reservationPeriod
        || selectionEnd >= reservationMs || subchannels < 1 || subchannels > 2
        || (retainedPercent != 20 && retainedPercent != 35 && retainedPercent != 50)
        || (counterOverride != 0 && (counterOverride < 5 || counterOverride > 15))
        || !std::isfinite(keepProbability) || keepProbability < 0 || keepProbability > 0.8
        || (feedbackPeriod != 1 && feedbackPeriod != 2 && feedbackPeriod != 4)
        || (feedbackMinGap != 2 && feedbackMinGap != 3)
        || maxRetransmissions < 0 || maxRetransmissions > 1 || overhead < 0 || block <= overhead)
        throw cRuntimeError("Invalid Mode 2 profile parameters");
    if (!std::isfinite(frequency) || frequency <= 0 || !std::isfinite(txPowerDbm)
        || std::abs(txPowerDbm) > 100 || !std::isfinite(sourceCompetitorLoss) || sourceCompetitorLoss < 0
        || sourceCompetitorLoss > 200 || !std::isnormal(noisePower) || !std::isnormal(controlThreshold)
        || !std::isnormal(secondStageThreshold) || !std::isnormal(dataThreshold) || !std::isnormal(feedbackThreshold))
        throw cRuntimeError("Invalid Mode 2 link budget");
    configurePool();
    configureThresholds();

    attemptsSignal = registerSignal("attempts");
    transmissionSlotSignal = registerSignal("transmissionSlot");
    controlSignal = registerSignal("controlDecoded");
    secondStageSignal = registerSignal("secondStageDecoded");
    dataSignal = registerSignal("dataDecoded");
    deliveredSignal = registerSignal("delivered");
    retransmissionsSignal = registerSignal("retransmissions");
    droppedSignal = registerSignal("dropped");
    feedbackSignal = registerSignal("feedback");
    overlapSignal = registerSignal("overlap");
    sinrSignal = registerSignal("sinr");
    slotEnd = new cMessage("mode2SlotEnd");
    slotEnd->setSchedulingPriority(-100);

    EV_INFO << "mode2 pool logicalSlots=" << physicalIndices.size() << " cycleSlots=" << CYCLE_SLOTS
            << " reservationSlots=" << reservationSlots << " subchannels=" << subchannels << endl;
}

void Mode2Pool::configurePool()
{
    const std::string bitmap = par("poolBitmap").stdstringValue();
    if (bitmap.empty() || bitmap.size() > 160 || bitmap.find_first_not_of("01") != std::string::npos
        || bitmap.find('1') == std::string::npos)
        throw cRuntimeError("Mode 2 pool bitmap must contain 1 to 160 binary digits and at least one set bit");
    std::array<bool, CYCLE_SLOTS> unavailable{};
    std::istringstream configured(par("unavailableSlots").stdstringValue());
    int index;
    while (configured >> index) {
        if (index < 0 || index >= CYCLE_SLOTS || unavailable[index])
            throw cRuntimeError("Mode 2 unavailable slot indices must be distinct and within the cycle");
        unavailable[index] = true;
    }
    if (!configured.eof())
        throw cRuntimeError("Mode 2 unavailable slots must be space-separated integer indices");
    const int usable = std::count(unavailable.begin(), unavailable.end(), false);
    const int reserved = usable % bitmap.size();
    int usableIndex = 0, bitmapIndex = 0, reservedIndex = 0;
    logicalIndices.fill(-1);
    for (int slot = 0; slot < CYCLE_SLOTS; ++slot) {
        if (unavailable[slot])
            continue;
        const int index = usableIndex++;
        // Space the reserved slots over the initial eligible set before applying the bitmap.
        if (reservedIndex < reserved && index == reservedIndex * usable / reserved) {
            ++reservedIndex;
            continue;
        }
        if (bitmap[bitmapIndex++ % bitmap.size()] == '1') {
            logicalIndices[slot] = physicalIndices.size();
            physicalIndices.push_back(slot);
        }
    }
    reservationSlots = physicalIndices.size() * reservationMs / CYCLE_SLOTS;
    if (reservationSlots < 1)
        throw cRuntimeError("Mode 2 pool has no usable logical reservation period");
}

void Mode2Pool::configureThresholds()
{
    const auto values = par("rsrpThresholds").stdstringValue();
    thresholdsDbm.fill(par("rsrpThresholdDbm"));
    if (!values.empty()) {
        std::istringstream configured(values);
        for (double& threshold : thresholdsDbm)
            if (!(configured >> threshold))
                throw cRuntimeError("Mode 2 rsrpThresholds requires exactly 64 RSRP values in dBm");
        std::string extra;
        if (configured >> extra)
            throw cRuntimeError("Mode 2 rsrpThresholds requires exactly 64 RSRP values in dBm");
    }
    for (double threshold : thresholdsDbm)
        if (!std::isfinite(threshold) || std::abs(threshold) > 500)
            throw cRuntimeError("Invalid Mode 2 RSRP threshold");
}

Mode2Pool::Slot Mode2Pool::logical(Slot physical) const
{
    const int offset = logicalIndices[physical % CYCLE_SLOTS];
    return offset < 0 ? -1 : (physical / CYCLE_SLOTS) * physicalIndices.size() + offset;
}

Mode2Pool::Slot Mode2Pool::physical(Slot logical) const
{
    const auto count = static_cast<Slot>(physicalIndices.size());
    return (logical / count) * CYCLE_SLOTS + physicalIndices[logical % count];
}

Mode2Pool::Slot Mode2Pool::feedbackSlot(Slot dataLogical) const
{
    const auto count = static_cast<Slot>(physicalIndices.size());
    const Slot earliest = dataLogical + feedbackMinGap;
    const Slot withinCycle = earliest % count;
    const Slot occasion = withinCycle + (feedbackPeriod - withinCycle % feedbackPeriod) % feedbackPeriod;
    return physical(earliest - withinCycle + std::min(occasion, count));
}

void Mode2Pool::handleMessage(cMessage *message)
{
    if (message == slotEnd) {
        auto first = work.begin();
        auto physical = first->first;
        auto slot = std::move(first->second);
        work.erase(first);
        resolve(physical, slot);
    }
    else
        submit(check_and_cast<Packet *>(message));
    scheduleNextSlot();
}

void Mode2Pool::scheduleNextSlot()
{
    if (!work.empty()) {
        const auto end = timeOf(work.begin()->first + 1);
        if (!slotEnd->isScheduled() || slotEnd->getArrivalTime() != end)
            rescheduleAt(end, slotEnd);
    }
}

void Mode2Pool::pruneSensing(StationState& station, Slot now)
{
    const auto first = now - sensingSlots;
    while (!station.missed.empty() && station.missed.front() < first)
        station.missed.pop_front();
    while (!station.observations.empty() && station.observations.front().physical < first)
        station.observations.pop_front();
}

std::vector<Mode2Pool::Resource> Mode2Pool::candidates(int sender, Slot now, simtime_t deadline,
                                                       int repetitions, bool evaluateGrant)
{
    auto& station = stations[sender];
    pruneSensing(station, now);
    // TS 38.214 8.1.4 step 1 caps the inclusive window end at the remaining
    // budget. The original profile first removes slots that finish too late.
    const Slot deadlineSlot = deadline.inUnit(SIMTIME_MS);
    const Slot last = selectionWindowMin == 0 ? std::min(now + selectionEnd, deadlineSlot - 1) :
                      std::min(now + std::max(selectionEnd, selectionWindowMin), deadlineSlot);
    const auto sensingEnd = now - sensingProcessingSlots; // Exclusive.
    std::vector<Candidate> grid;
    for (Slot slot = now + selectionStart; slot <= last; ++slot) {
        const Slot poolSlot = logical(slot);
        if (poolSlot < 0)
            continue;
        // A retained grant is checked against newly observed SCI. Speculative
        // reservations in the station's own previous transmit slots apply to
        // fresh selections only in this profile.
        const bool missed = !evaluateGrant && std::any_of(station.missed.begin(), station.missed.end(), [&](Slot previous) {
            return previous < sensingEnd && logical(previous) + reservationSlots == poolSlot;
        });
        for (int subchannel = 0; subchannel < subchannels; ++subchannel) {
            double excess = -std::numeric_limits<double>::infinity();
            for (const auto& observed : station.observations) {
                if (observed.physical >= sensingEnd || observed.resource.subchannel != subchannel)
                    continue;
                // With one allowed reservation interval larger than T2, Q is one.
                const auto distance = observed.resource.logical + reservationSlots - poolSlot;
                if (distance < 0 || distance % reservationSlots || distance / reservationSlots >= repetitions)
                    continue;
                const auto index = (station.priority - 1) * 8 + observed.priority - 1;
                excess = std::max(excess, observed.rsrpDbm - thresholdsDbm[index]);
            }
            grid.push_back({{poolSlot, subchannel}, missed, excess});
        }
    }
    if (grid.empty())
        return {};
    const auto minimum = (grid.size() * retainedPercent + 99) / 100;
    const bool resetMissed = std::count_if(grid.begin(), grid.end(), [](const Candidate& candidate) {
        return !candidate.missed;
    }) < static_cast<decltype(grid)::difference_type>(minimum);
    std::vector<Resource> remaining;
    for (int increase = 0; ; increase += 3) {
        remaining.clear();
        for (const auto& candidate : grid)
            if ((!candidate.missed || resetMissed) && candidate.thresholdExcess <= increase)
                remaining.push_back(candidate.resource);
        EV_INFO << "mode2 filter tx=" << role(sender) << " now=" << now
                << " reevaluation=" << evaluateGrant
                << " windowStart=" << now + selectionStart << " windowEnd=" << last
                << " senseStart=" << std::max(Slot(0), now - sensingSlots) << " senseEnd=" << sensingEnd
                << " repetitions=" << repetitions
                << " total=" << grid.size() << " minimum=" << minimum << " resetMissed=" << resetMissed
                << " thresholdIncreaseDb=" << increase << " remaining=" << remaining.size();
        for (const auto& resource : remaining)
            EV_INFO << " " << physical(resource.logical) << ":" << resource.subchannel;
        EV_INFO << endl;
        if (remaining.size() >= minimum)
            return remaining;
    }
}

int Mode2Pool::newCounter()
{
    return counterOverride ? counterOverride : intuniform(5, 15);
}

std::optional<Mode2Pool::Resource> Mode2Pool::select(int sender, Slot now, simtime_t deadline, bool initial)
{
    auto& station = stations[sender];
    auto& grant = station.grant;
    // Keep the receiver's completion deadline separate from the radio report.
    // In particular, trimming before sensing could trigger a different step 5a reset.
    auto eligibleResources = [&](int repetitions, bool reevaluate) {
        auto resources = candidates(sender, now, deadline, repetitions, reevaluate);
        if (selectionWindowMin != 0)
            resources.erase(std::remove_if(resources.begin(), resources.end(), [&](const Resource& resource) {
                return timeOf(physical(resource.logical) + 1) > deadline;
            }), resources.end());
        return resources;
    };
    if (initial && grant && (grant->remaining > 0 || (keepProbability > 0 && uniform(0, 1) < keepProbability))) {
        const int remaining = grant->remaining > 0 ? grant->remaining : newCounter();
        const auto eligible = eligibleResources(remaining, true);
        if (std::find(eligible.begin(), eligible.end(), grant->next) != eligible.end()) {
            grant->remaining = remaining;
            EV_INFO << "mode2 grant tx=" << role(sender) << " action=keep remaining=" << grant->remaining << endl;
            return grant->next;
        }
    }
    const int repetitions = initial ? newCounter() : 1;
    const auto eligible = eligibleResources(repetitions, false);
    if (eligible.empty())
        return {};
    const auto index = station.preference < 0 ? intuniform(0, eligible.size() - 1) :
                       station.preference % eligible.size();
    const auto selected = eligible[index];
    if (initial) {
        EV_INFO << "mode2 grant tx=" << role(sender) << " action=" << (grant ? "reselect" : "select")
                << " remaining=" << repetitions << endl;
        grant = Grant{selected, repetitions};
    }
    return selected;
}

void Mode2Pool::submit(Packet *packet)
{
    std::unique_ptr<Packet> owned(packet);
    int sender = 0;
    while (sender < STATION_COUNT && packet->getSenderModule() != stations[sender].denm.get())
        ++sender;
    if (sender == STATION_COUNT)
        throw cRuntimeError("Mode 2 expected a configured DENM sender");
    auto& station = stations[sender];
    if (station.pending || packet->getDataLength() > B(maxPayloadBytes)) {
        emit(droppedSignal, 1L);
        EV_INFO << "mode2 drop tx=" << role(sender) << " tree=" << packet->getTreeId()
                << " reason=" << (station.pending ? "busyHarqProcess" : "transportBlockSize") << endl;
        return;
    }
    const auto deadline = simTime() + packetDelayBudget;
    auto resource = select(sender, simTime().inUnit(SIMTIME_MS), deadline, true);
    if (!resource) {
        emit(droppedSignal, 1L);
        EV_INFO << "mode2 drop tx=" << role(sender) << " tree=" << packet->getTreeId() << " reason=noCandidate" << endl;
        return;
    }
    station.pending = true;
    auto transport = std::make_shared<Transport>(Transport{std::move(owned), sender, deadline});
    scheduleAttempt(transport, *resource, 0);
}

void Mode2Pool::scheduleAttempt(const std::shared_ptr<Transport>& transport, Resource resource, int number)
{
    const auto slot = physical(resource.logical);
    work[slot].data.push_back({transport, resource.subchannel, number});
    EV_INFO << "mode2 selected tx=" << role(transport->sender) << " tree=" << transport->packet->getTreeId()
            << " attempt=" << number << " physical=" << slot << " logical=" << resource.logical
            << " subchannel=" << resource.subchannel << endl;
}

double Mode2Pool::range(int sender, int receiver) const
{
    const auto a = stations[sender].mobility->getCurrentPosition();
    const auto b = stations[receiver].mobility->getCurrentPosition();
    return a.distance(b);
}

double Mode2Pool::receivedPowerDbm(int sender, int receiver, double distance) const
{
    constexpr double speedOfLight = 299792458;
    constexpr double fourPi = 12.566370614359172;
    const double blockage = (sender == SOURCE && receiver == COMPETITOR) ||
                            (sender == COMPETITOR && receiver == SOURCE) ? sourceCompetitorLoss : 0;
    return txPowerDbm - 20 * std::log10(fourPi * std::max(1.0, distance) * frequency / speedOfLight) - blockage;
}

void Mode2Pool::resolve(Slot physical, const SlotWork& slot)
{
    std::array<bool, STATION_COUNT> dataTransmitters{};
    for (const auto& attempt : slot.data)
        dataTransmitters[attempt.transport->sender] = true;
    auto busy = dataTransmitters;
    for (const auto& feedback : slot.feedback)
        if (feedback.response != DTX)
            busy[feedback.receiver] = true;
    for (int station = 0; station < STATION_COUNT; ++station) {
        pruneSensing(stations[station], physical);
        if (busy[station]) {
            stations[station].missed.push_back(physical);
            EV_INFO << "mode2 unmonitored station=" << role(station) << " physical=" << physical << endl;
        }
    }
    resolveData(physical, slot, busy);
    resolveFeedback(physical, slot, busy, dataTransmitters);
}

void Mode2Pool::resolveData(Slot physical, const SlotWork& slot,
                            const std::array<bool, STATION_COUNT>& busy)
{
    const auto logicalSlot = logical(physical);
    for (const auto& attempt : slot.data) {
        auto& transport = *attempt.transport;
        const int sender = transport.sender;
        const auto tree = transport.packet->getTreeId();
        auto& station = stations[sender];
        const bool reserve = attempt.number == 0;
        if (reserve) {
            --station.grant->remaining;
            station.grant->next.logical += reservationSlots;
        }
        emit(attemptsSignal, 1L);
        emit(transmissionSlotSignal, static_cast<long>(physical));
        if (attempt.number)
            emit(retransmissionsSignal, 1L);
        int competing = std::count_if(slot.data.begin(), slot.data.end(), [&](const Attempt& other) {
            return &other != &attempt && other.subchannel == attempt.subchannel;
        });
        emit(overlapSignal, long(competing > 0));
        EV_INFO << "mode2 attempt tx=" << role(sender) << " tree=" << tree << " attempt=" << attempt.number
                << " physical=" << physical << " logical=" << logicalSlot << " subchannel=" << attempt.subchannel
                << " competing=" << competing << " remaining=" << station.grant->remaining << endl;

        FeedbackResult response = DTX;
        for (int receiver = 0; receiver < STATION_COUNT; ++receiver) {
            if (receiver == sender)
                continue;
            const auto distance = range(sender, receiver);
            const auto receivedDbm = receivedPowerDbm(sender, receiver, distance);
            double interference = noisePower;
            for (const auto& other : slot.data)
                if (&other != &attempt && other.subchannel == attempt.subchannel && other.transport->sender != receiver)
                    interference += linear(receivedPowerDbm(other.transport->sender, receiver,
                                                           range(other.transport->sender, receiver)));
            const double sinr = linear(receivedDbm) / interference;
            const bool control = !busy[receiver] && sinr >= controlThreshold;
            const bool secondStage = control && sinr >= secondStageThreshold;
            const bool addressed = !feedbackEnabled || receiver == target(sender);
            const auto rsrp = receivedDbm - decibels(SUBCHANNEL_SUBCARRIERS);
            if (control && reserve)
                stations[receiver].observations.push_back({physical, {logicalSlot, attempt.subchannel},
                                                          station.priority, rsrp});
            if (secondStage && feedbackEnabled && addressed)
                transport.combinedSinr += sinr;
            const double decoderSinr = feedbackEnabled && addressed ? transport.combinedSinr : sinr;
            const bool data = secondStage && addressed && decoderSinr >= dataThreshold;
            if (secondStage && feedbackEnabled && addressed)
                response = data || transport.delivered ? ACK : NACK;
            emit(controlSignal, long(control));
            emit(secondStageSignal, long(secondStage));
            emit(dataSignal, long(data));
            emit(sinrSignal, decibels(sinr));
            EV_INFO << "mode2 receive tx=" << role(sender) << " rx=" << role(receiver) << " tree=" << tree
                    << " attempt=" << attempt.number << " physical=" << physical << " subchannel=" << attempt.subchannel
                    << " halfDuplex=" << busy[receiver] << " distanceM=" << distance
                    << " rsrpDbm=" << rsrp << " sinrDb=" << decibels(sinr)
                    << " control=" << control << " data=" << data << " secondStage=" << secondStage;
            if (feedbackEnabled && addressed && transport.combinedSinr > 0)
                EV_INFO << " combinedSinrDb=" << decibels(transport.combinedSinr);
            EV_INFO << endl;
            if (data && (!feedbackEnabled || !transport.delivered))
                deliver(transport, receiver, physical);
        }
        if (feedbackEnabled) {
            const Slot when = feedbackSlot(logicalSlot);
            work[when].feedback.push_back({attempt, target(sender), response});
        }
        else
            finishTransport(transport);
    }
}

void Mode2Pool::deliver(Transport& transport, int receiver, Slot physical)
{
    transport.delivered |= receiver == target(transport.sender);
    if (receiver == target(transport.sender))
        emit(deliveredSignal, 1L);
    EV_INFO << "mode2 delivered tx=" << role(transport.sender) << " rx=" << role(receiver)
            << " tree=" << transport.packet->getTreeId() << " physical=" << physical << endl;
    sendDirect(transport.packet->dup(), stations[receiver].denm.get(), "sidelinkIn");
}

void Mode2Pool::finishTransport(const Transport& transport)
{
    stations[transport.sender].pending = false;
    if (!transport.delivered) {
        emit(droppedSignal, 1L);
        EV_INFO << "mode2 drop tx=" << role(transport.sender) << " tree=" << transport.packet->getTreeId()
                << " reason=noDelivery" << endl;
    }
}

void Mode2Pool::resolveFeedback(Slot physical, const SlotWork& slot,
                                const std::array<bool, STATION_COUNT>& busy,
                                const std::array<bool, STATION_COUNT>& dataTransmitters)
{
    for (const auto& feedback : slot.feedback) {
        auto& transport = *feedback.attempt.transport;
        const int sender = transport.sender;
        double interference = noisePower;
        for (const auto& other : slot.feedback)
            if (&other != &feedback && other.response != DTX && !dataTransmitters[other.receiver] &&
                other.attempt.subchannel == feedback.attempt.subchannel && other.receiver != sender)
                interference += linear(receivedPowerDbm(other.receiver, sender, range(other.receiver, sender)));
        const auto distance = range(feedback.receiver, sender);
        const auto sinr = linear(receivedPowerDbm(feedback.receiver, sender, distance)) / interference;
        const auto sent = dataTransmitters[feedback.receiver] ? DTX : feedback.response;
        const auto received = !busy[sender] && sinr >= feedbackThreshold ? sent : DTX;
        emit(feedbackSignal, long(received));
        EV_INFO << "mode2 feedback tx=" << role(feedback.receiver) << " rx=" << role(sender)
                << " tree=" << transport.packet->getTreeId() << " attempt=" << feedback.attempt.number
                << " physical=" << physical << " logical=" << logical(physical)
                << " sent=" << sent << " received=" << received << " distanceM=" << distance
                << " sinrDb=" << decibels(sinr) << endl;
        if (received != ACK && feedback.attempt.number < maxRetransmissions) {
            auto resource = select(sender, physical + 1, transport.deadline, false);
            if (resource) {
                scheduleAttempt(feedback.attempt.transport, *resource, feedback.attempt.number + 1);
                continue;
            }
        }
        finishTransport(transport);
    }
}

} // namespace inet
