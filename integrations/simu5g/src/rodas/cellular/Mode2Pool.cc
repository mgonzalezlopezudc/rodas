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
#include <string_view>
#include <vector>

#include "Mode2Provisioning.h"
#include "Pc5Sci.h"
#include "Pc5SciBits.h"
#include "Pc5Signaling.h"
#include "Pc5Messages.h"
#include "inet/common/ModuleAccess.h"
#include "inet/common/SimpleModule.h"
#include "inet/common/packet/Packet.h"
#include "inet/mobility/contract/IMobility.h"

namespace inet {

class Mode2Pool : public SimpleModule
{
    using Slot = int64_t;
    static constexpr int CYCLE_MS = 10240;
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
        int period;
        double rsrpDbm;
    };
    struct Grant {
        Resource next;
        int remaining;
        bool advertised = false;
    };
    struct StationState {
        opp_component_ptr<cModule> denm;
        opp_component_ptr<IMobility> mobility;
        int priority;
        int preference;
        int service;
        int pqi;
        int acceptedPqi;
        std::vector<int> acceptedServices;
        std::deque<Slot> missed;
        std::deque<Observation> observations;
        std::optional<Grant> grant;
        bool pending = false;
        std::array<bool, STATION_COUNT> peers{};
        std::array<std::optional<Pc5Signaling>, STATION_COUNT> responses;
        unsigned transaction = 0;
        uint8_t pc5Sequence = 0;
        cMessage *serviceTimer = nullptr;
        std::unique_ptr<Packet> awaitingResponse;
        simtime_t serviceDeadline;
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
        std::vector<int> reviews;
        std::vector<Attempt> data;
        std::vector<Feedback> feedback;
    };
    struct Candidate {
        Resource resource;
        bool missed;
        double thresholdExcess;
        double higherPriorityExcess;
    };

    std::array<StationState, STATION_COUNT> stations;
    bool networkMode = false;
    Mode2Provisioning provisioning;
    std::string activeBitmap;
    std::vector<bool> receiveSlots;
    std::vector<int> logicalIndices;
    std::vector<int> physicalIndices;
    std::array<double, 64> thresholdsDbm;
    std::map<Slot, SlotWork> work;
    cMessage *slotEnd = nullptr;
    int reservationMs, reservationSlots, competitorMs, competitorSlots, sensingSlots, sensingProcessingSlots;
    int cycleSlots, slotsPerMs, lateCheckSlots;
    bool preemptionEnabled;
    int poolStartRb = 0;
    int subchannels, selectionStart, selectionEnd, selectionWindowMin, retainedPercent, counterOverride;
    int feedbackPeriod, feedbackMinGap, maxRetransmissions, maxPayloadBytes;
    double frequency, txPowerDbm, noisePower, controlThreshold, secondStageThreshold, dataThreshold;
    double feedbackThreshold, keepProbability, sourceCompetitorLoss;
    bool feedbackEnabled, resourceCapacityEnabled, mcsDecoderEnabled, serviceResponseLoss, serializedPc5;
    int dataMcs, bearerOverheadBytes;
    simtime_t packetDelayBudget, serviceResponseDelay;
    simsignal_t attemptsSignal, transmissionSlotSignal, controlSignal, secondStageSignal, dataSignal;
    simsignal_t deliveredSignal, retransmissionsSignal, droppedSignal, feedbackSignal;
    simsignal_t overlapSignal, sinrSignal;

    void initialize() override;
    void handleMessage(cMessage *message) override;
    void handleParameterChange(const char *name) override;

    void configurePool();
    void applyBitmap(const std::string& bitmap);
    std::vector<bool> enabledSlots(const std::string& bitmap) const;
    void clearPoolHistory();
    void configureThresholds();
    void submit(Packet *packet);
    void traceSignaling(const Pc5Signaling& message);
    Pc5Signaling wireSignaling(Pc5Signaling message);
    Pc5Signaling receiveRequest(const Pc5Signaling& request);
    void admit(int sender, std::unique_ptr<Packet> owned, simtime_t deadline);
    void resolve(Slot physical, const SlotWork& slot);
    void resolveData(Slot physical, const SlotWork& slot,
                     const std::array<bool, STATION_COUNT>& busy);
    void resolveFeedback(Slot physical, const SlotWork& slot,
                         const std::array<bool, STATION_COUNT>& busy,
                         const std::array<bool, STATION_COUNT>& dataTransmitters);
    void review(int sender, Slot now);
    int period(int sender) const { return sender == COMPETITOR ? competitorSlots : reservationSlots; }
    void scheduleNextSlot();
    void scheduleAttempt(const std::shared_ptr<Transport>& transport, Resource resource, int number);
    void deliver(Transport& transport, int receiver, Slot physical);
    void finishTransport(const Transport& transport);
    void pruneSensing(StationState& station, Slot now);
    std::vector<Resource> candidates(int sender, Slot now, simtime_t deadline,
                                     int repetitions, bool evaluateGrant, bool *preempt = nullptr);
    std::optional<Resource> select(int sender, Slot now, simtime_t deadline, bool initial, int bytes);
    int capacity(Slot logicalSlot) const;
    double range(int sender, int receiver) const;
    double receivedPowerDbm(int sender, int receiver, double distance) const;
    int newCounter();
    Slot logical(Slot physical) const;
    Slot physical(Slot logical) const;
    Slot feedbackSlot(Slot dataLogical) const;
    int target(int sender) const { return sender == DESTINATION ? SOURCE : DESTINATION; }

    static double linear(double decibels) { return std::pow(10.0, decibels / 10); }
    static double decibels(double ratio) { return 10 * std::log10(ratio); }
    simtime_t timeOf(Slot slot) const { return SimTime(slot * (1000 / slotsPerMs), SIMTIME_US); }
    Slot slotOf(simtime_t time) const { return time.inUnit(SIMTIME_US) / (1000 / slotsPerMs); }
    static const char *role(int station);

  public:
    ~Mode2Pool() override
    {
        cancelAndDelete(slotEnd);
        for (auto& station : stations)
            cancelAndDelete(station.serviceTimer);
    }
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
        station.service = par((name + "Service").c_str());
        station.pqi = par((name + "Pqi").c_str());
        station.acceptedPqi = par((name + "AcceptedPqi").c_str());
        if (station.pqi < 1 || station.pqi > 255 || station.acceptedPqi < 0 || station.acceptedPqi > 255)
            throw cRuntimeError("Invalid Mode 2 PQI");
        if (station.service < 0 || station.service > 255)
            throw cRuntimeError("Mode 2 service must be in 0..255");
        std::istringstream offered(par((name + "AcceptedServices").c_str()).stdstringValue());
        std::string token;
        while (offered >> token) {
            int offeredService;
            std::istringstream number(token);
            if (!(number >> offeredService) || !number.eof() || offeredService < 1 || offeredService > 255)
                throw cRuntimeError("Invalid accepted Mode 2 service");
            station.acceptedServices.push_back(offeredService);
        }
        if (station.acceptedServices.empty() && station.service) station.acceptedServices.push_back(station.service);
        if (station.priority < 1 || station.priority > 8 || station.preference < -1)
            throw cRuntimeError("Invalid Mode 2 priority or preference for %s", name.c_str());
        for (int previous = 0; previous < i; ++previous)
            if (station.denm.get() == stations[previous].denm.get())
                throw cRuntimeError("Mode 2 requires distinct DENM modules");
    }

    auto sensingWindow = SimTime(par("sensingWindow").doubleValue());
    auto reservationPeriod = SimTime(par("reservationPeriod").doubleValue());
    const int numerology = par("numerology");
    if (numerology < 0 || numerology > 2)
        throw cRuntimeError("Expected Mode 2 numerology 0, 1 or 2");
    slotsPerMs = 1 << numerology;
    cycleSlots = CYCLE_MS * slotsPerMs;
    sensingSlots = slotOf(sensingWindow);
    lateCheckSlots = par("lateCheckSlots");
    preemptionEnabled = par("preemptionEnabled");
    auto competitorPeriod = SimTime(par("competitorReservationPeriod").doubleValue());
    if (competitorPeriod == SIMTIME_ZERO)
        competitorPeriod = reservationPeriod;
    competitorMs = competitorPeriod.inUnit(SIMTIME_MS);
    reservationMs = reservationPeriod.inUnit(SIMTIME_MS);
    packetDelayBudget = par("packetDelayBudget").doubleValue();
    serviceResponseDelay = par("serviceResponseDelay");
    serviceResponseLoss = par("serviceResponseLoss");
    serializedPc5 = par("serializedPc5");
    if (serviceResponseDelay < SIMTIME_ZERO)
        throw cRuntimeError("Negative Mode 2 service response delay");
    sensingProcessingSlots = par("sensingProcessingSlots");
    subchannels = par("subchannels");
    // Restricted UPER profile of SL-ResourcePool-r16: only n10 subchannel size
    // and number of subchannels are present. Reject all other fields/extensions.
    const std::string rrc = par("rrcPoolUper").stdstringValue();
    if (!rrc.empty()) {
        // Two UPER shapes: size/count, optionally with start RB. Start RB is
        // retained as pool metadata; all stations share the same pool here.
        uint64_t value = 0;
        if ((rrc.size() != 10 && rrc.size() != 12) || rrc.find_first_not_of("0123456789abcdefABCDEF") != std::string::npos)
            throw cRuntimeError("Unsupported or invalid SL-ResourcePool-r16 UPER profile");
        value = std::stoull(rrc, nullptr, 16);
        int startRb = 0;
        if (rrc.size() == 10) {
            if ((value & ~uint64_t(0x40)) != 0x0480000000ULL)
                throw cRuntimeError("Unsupported or invalid SL-ResourcePool-r16 UPER profile");
            subchannels = 1 + ((value >> 6) & 1);
        }
        else {
            if ((value & ~uint64_t(0x7ffe0)) != 0x058000000000ULL)
                throw cRuntimeError("Unsupported or invalid SL-ResourcePool-r16 UPER profile");
            startRb = (value >> 10) & 511;
            const int count = ((value >> 5) & 31) + 1;
            if (startRb > 265 || count > 2)
                throw cRuntimeError("Unsupported or invalid SL-ResourcePool-r16 UPER profile");
            subchannels = count;
            poolStartRb = startRb;
        }
        EV_INFO << "mode2 rrc encoding=uper subchannels=" << subchannels << " sizePrb=10 startRb=" << startRb << endl;
    }
    selectionStart = par("selectionStartSlots");
    selectionEnd = par("selectionEndSlots");
    selectionWindowMin = par("selectionWindowMinSlots");
    // TS 38.331 SL-SelectionWindowConfig-r16 uses a base value scaled by 2^mu.
    if (selectionWindowMin != 0 && selectionWindowMin != 1 && selectionWindowMin != 5 &&
        selectionWindowMin != 10 && selectionWindowMin != 20)
        throw cRuntimeError("Expected selectionWindowMinSlots of 0, 1, 5, 10 or 20");
    selectionWindowMin *= slotsPerMs;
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
    bearerOverheadBytes = overhead;
    resourceCapacityEnabled = par("resourceCapacityEnabled");
    mcsDecoderEnabled = par("mcsDecoderEnabled");
    dataMcs = par("dataMcs");
    const double margin = par("mcsDecoderMarginDb");
    if (dataMcs < 0 || dataMcs > 28)
        throw cRuntimeError("Expected data MCS table 1 index from 0 to 28");
    if (!std::isfinite(margin) || std::abs(margin) > 100)
        throw cRuntimeError("Invalid MCS decoder margin");
    if (mcsDecoderEnabled) {
        static constexpr int rates[] = {120, 157, 193, 251, 308, 379, 449, 526, 602, 679,
                                        340, 378, 434, 490, 553, 616, 658, 438, 466, 517,
                                        567, 616, 666, 719, 772, 822, 873, 910, 948};
        const int modulation = dataMcs < 10 ? 2 : dataMcs < 17 ? 4 : 6;
        const double efficiency = modulation * rates[dataMcs] / 1024.0;
        dataThreshold = (std::exp2(efficiency) - 1) * linear(margin);
    }

    if (sensingWindow != timeOf(sensingSlots) || (sensingSlots != 100 * slotsPerMs && sensingSlots != 1100 * slotsPerMs)
        || reservationPeriod != SimTime(reservationMs, SIMTIME_MS) || reservationMs < 100 || reservationMs > 1000
        || competitorPeriod != SimTime(competitorMs, SIMTIME_MS) || competitorMs < 100 || competitorMs > 1000
        || competitorMs % 100 != 0 || packetDelayBudget >= competitorPeriod
        || (lateCheckSlots != 0 && (lateCheckSlots < selectionStart || lateCheckSlots > selectionEnd))
        || (preemptionEnabled && lateCheckSlots == 0)
        || reservationMs % 100 != 0 || sensingProcessingSlots < 1 || sensingProcessingSlots >= sensingSlots
        || selectionStart < 1 || selectionStart > 2 * slotsPerMs + 1 || selectionEnd < selectionStart
        || packetDelayBudget <= timeOf(selectionStart) || packetDelayBudget >= reservationPeriod
        || selectionEnd >= std::min(reservationMs, competitorMs) * slotsPerMs || subchannels < 1 || subchannels > 2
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
    if (*par("networkObservation").stringValue())
        throw cRuntimeError("Supply Mode 2 network observations after startup");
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

    EV_INFO << "mode2 pool logicalSlots=" << physicalIndices.size() << " cycleSlots=" << cycleSlots
            << " reservationSlots=" << reservationSlots << " subchannels=" << subchannels << endl;
}

void Mode2Pool::handleParameterChange(const char *name)
{
    SimpleModule::handleParameterChange(name);
    if (!slotEnd || !name)
        return;
    if (std::string_view(name) == "networkObservation") {
        if (!networkMode)
            throw cRuntimeError("Mode 2 observations require network pool selection");
        if (!work.empty())
            throw cRuntimeError("Cannot update Mode 2 observations with scheduled slot work");
        const bool wasExceptional = provisioning.exceptional();
        provisioning.observe(par(name).stdstringValue(), frequency, simTime(),
                             slotsPerMs == 1 && subchannels == 2 && poolStartRb == 0);
        const bool configured = !provisioning.bitmap().empty();
        // Receive monitoring follows the common configuration even when
        // a dedicated transmit map overrides the common transmit pool.
        const auto& rx = provisioning.receiveBitmap();
        receiveSlots = rx.empty() ? std::vector<bool>{} : enabledSlots(rx);
        if (wasExceptional != provisioning.exceptional())
            clearPoolHistory();
        if (provisioning.blocked())
            clearPoolHistory();
        else
            applyBitmap(configured ? provisioning.bitmap() : par("poolBitmap").stdstringValue());
        EV_INFO << "mode2 coverage covered=" << int(provisioning.inCoverage())
                << " cell=" << provisioning.cell() << " tag=" << provisioning.tag()
                << " source=" << (provisioning.blocked() ? "blocked" : provisioning.exceptional() ? "exceptional" :
                                  provisioning.hasDedicated() ? "dedicated" :
                                  configured ? "common" : "preconfigured")
                << " bitmap=" << (provisioning.blocked() ? "-" : activeBitmap)
                << " rxBitmap=" << (rx.empty() ? "shared" : rx)
                << " connection=" << provisioning.connection() << endl;
    }
    else if (std::string_view(name) == "poolSource") {
        if (networkMode || par("poolSource").stdstringValue() == "network")
            throw cRuntimeError("Select Mode 2 network provisioning only at startup");
        configurePool();
        EV_INFO << "mode2 poolSource source=" << par("poolSource").stringValue() << " bitmap=" << activeBitmap << endl;
    }
}

void Mode2Pool::configurePool()
{
    const std::string source = par("poolSource").stdstringValue();
    if (source == "acquiring") {
        if (activeBitmap.empty())
            throw cRuntimeError("Mode 2 acquisition needs a previously applied pool");
        return;
    }
    networkMode = source == "network";
    const char *parameter = (networkMode || source == "preconfigured") ? "poolBitmap" :
        source == "common" ? "commonPoolBitmap" : source == "dedicated" ? "dedicatedPoolBitmap" : nullptr;
    if (!parameter)
        throw cRuntimeError("Unknown Mode 2 pool source '%s'", source.c_str());
    applyBitmap(par(parameter).stdstringValue());
}

void Mode2Pool::applyBitmap(const std::string& bitmap)
{
    if (!activeBitmap.empty()) {
        if (bitmap == activeBitmap)
            return;
        // A scheduled transmission or feedback still refers to the old logical slot map.
        if (!work.empty())
            throw cRuntimeError("Cannot replace the Mode 2 pool with scheduled slot work");
    }
    auto enabled = enabledSlots(bitmap);
    physicalIndices.clear();
    logicalIndices.assign(cycleSlots, -1);
    for (int slot = 0; slot < cycleSlots; ++slot) {
        if (enabled[slot]) {
            logicalIndices[slot] = physicalIndices.size();
            physicalIndices.push_back(slot);
        }
    }
    reservationSlots = physicalIndices.size() * reservationMs / CYCLE_MS;
    competitorSlots = physicalIndices.size() * competitorMs / CYCLE_MS;
    if (reservationSlots < 1 || competitorSlots < 1)
        throw cRuntimeError("Mode 2 pool has no usable logical reservation period");
    activeBitmap = bitmap;
    clearPoolHistory();
}

std::vector<bool> Mode2Pool::enabledSlots(const std::string& bitmap) const
{
    if (bitmap.empty() || bitmap.size() > 160 || bitmap.find_first_not_of("01") != std::string::npos
        || bitmap.find('1') == std::string::npos)
        throw cRuntimeError("Mode 2 pool bitmap must contain 1 to 160 binary digits and at least one set bit");
    std::vector<bool> unavailable(cycleSlots);
    std::istringstream configured(par("unavailableSlots").stdstringValue());
    int index;
    while (configured >> index) {
        if (index < 0 || index >= cycleSlots || unavailable[index])
            throw cRuntimeError("Mode 2 unavailable slot indices must be distinct and within the cycle");
        unavailable[index] = true;
    }
    if (!configured.eof())
        throw cRuntimeError("Mode 2 unavailable slots must be space-separated integer indices");
    const int usable = std::count(unavailable.begin(), unavailable.end(), false);
    const int reserved = usable % bitmap.size();
    int usableIndex = 0, bitmapIndex = 0, reservedIndex = 0;
    std::vector<bool> enabled(cycleSlots);
    for (int slot = 0; slot < cycleSlots; ++slot) {
        if (unavailable[slot])
            continue;
        const int index = usableIndex++;
        // Space the reserved slots over the initial eligible set before applying the bitmap.
        if (reservedIndex < reserved && index == reservedIndex * usable / reserved) {
            ++reservedIndex;
            continue;
        }
        enabled[slot] = bitmap[bitmapIndex++ % bitmap.size()] == '1';
    }
    return enabled;
}

void Mode2Pool::clearPoolHistory()
{
    // Grants and sensing projections use pool-relative indices. Established
    // service relationships survive a change in the time resource pattern.
    for (auto& station : stations) {
        station.grant.reset();
        station.observations.clear();
        station.missed.clear();
    }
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
    const int offset = logicalIndices[physical % cycleSlots];
    return offset < 0 ? -1 : (physical / cycleSlots) * physicalIndices.size() + offset;
}

Mode2Pool::Slot Mode2Pool::physical(Slot logical) const
{
    const auto count = static_cast<Slot>(physicalIndices.size());
    return (logical / count) * cycleSlots + physicalIndices[logical % count];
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
    else if (message->isSelfMessage()) {
        const int sender = message->getKind();
        auto& station = stations.at(sender);
        station.pending = false;
        if (simTime() >= station.serviceDeadline) {
            for (int receiver = 0; receiver < STATION_COUNT; ++receiver)
                if (receiver != sender && !station.peers[receiver])
                    traceSignaling({Pc5Signaling::Type::Timeout, sender, receiver, station.service, 1, station.pqi, station.transaction});
            EV_INFO << "mode2 drop tx=" << role(sender) << " tree=" << station.awaitingResponse->getTreeId()
                    << " reason=serviceTimeout" << endl;
            emit(droppedSignal, 1L);
            station.awaitingResponse.reset();
            for (auto& response : station.responses) response.reset();
        }
        else
            admit(sender, std::move(station.awaitingResponse), station.serviceDeadline);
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
                                                       int repetitions, bool evaluateGrant, bool *preempt)
{
    auto& station = stations[sender];
    pruneSensing(station, now);
    // TS 38.214 8.1.4 step 1 caps the inclusive window end at the remaining
    // budget. The original profile first removes slots that finish too late.
    const Slot deadlineSlot = slotOf(deadline);
    const Slot last = selectionWindowMin == 0 ? std::min(now + selectionEnd, deadlineSlot - 1) :
                      std::min(now + std::max(selectionEnd, selectionWindowMin), deadlineSlot);
    if (provisioning.exceptional()) {
        // No normal sensing results. Draw from the exceptional grid
        // without applying missed-slot or SCI exclusions.
        std::vector<Resource> available;
        for (Slot slot = now + selectionStart; slot <= last; ++slot) {
            const Slot poolSlot = logical(slot);
            if (poolSlot >= 0)
                for (int subchannel = 0; subchannel < subchannels; ++subchannel)
                    available.push_back({poolSlot, subchannel});
        }
        EV_INFO << "mode2 exceptional tx=" << role(sender) << " now=" << now;
        for (const auto& resource : available)
            EV_INFO << " " << physical(resource.logical) << ":" << resource.subchannel;
        EV_INFO << endl;
        return available;
    }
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
            return previous < sensingEnd && (logical(previous) + reservationSlots == poolSlot ||
                                            logical(previous) + competitorSlots == poolSlot);
        });
        for (int subchannel = 0; subchannel < subchannels; ++subchannel) {
            double excess = -std::numeric_limits<double>::infinity();
            double higherPriorityExcess = excess;
            for (const auto& observed : station.observations) {
                if (observed.physical >= sensingEnd || observed.resource.subchannel != subchannel)
                    continue;
                // Both reservation intervals exceed T2, so each decoded SCI projects once.
                const auto distance = observed.resource.logical + observed.period - poolSlot;
                if (distance < 0 || distance % period(sender) || distance / period(sender) >= repetitions)
                    continue;
                const auto index = (station.priority - 1) * 8 + observed.priority - 1;
                const double margin = observed.rsrpDbm - thresholdsDbm[index];
                excess = std::max(excess, margin);
                if (observed.priority < station.priority)
                    higherPriorityExcess = std::max(higherPriorityExcess, margin);
            }
            grid.push_back({{poolSlot, subchannel}, missed, excess, higherPriorityExcess});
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
        if (remaining.size() >= minimum) {
            // TS 38.214 8.1.4 applies the final relaxed threshold to the higher-priority SCI itself.
            if (preempt)
                *preempt = std::any_of(grid.begin(), grid.end(), [&](const Candidate& candidate) {
                    return candidate.resource == station.grant->next && candidate.higherPriorityExcess > increase;
                });
            return remaining;
        }
    }
}

int Mode2Pool::newCounter()
{
    return counterOverride ? counterOverride : intuniform(5, 15);
}

int Mode2Pool::capacity(Slot logicalSlot) const
{
    // Fixed pool profile: 10 PRBs, 2 PSCCH symbols, 2 DMRS symbols, one
    // subchannel, table 1 and the SCI overhead used in the comparison probe.
    // Configured PSFCH occasions consume three symbols even when no feedback is sent.
    // Like feedbackSlot(), restart the occasion phase at each pool cycle.
    const auto withinCycle = logicalSlot % static_cast<Slot>(physicalIndices.size());
    const bool psfch = feedbackEnabled && withinCycle % feedbackPeriod == 0;
    // Generated by reference/pc5_27.cc against the pinned 5G-LENA pool.
    static constexpr int withoutPsfch[] = {23, 34, 42, 57, 72, 92, 111, 133, 153, 177, 165, 185, 217, 241, 277, 309, 333, 325, 341, 388, 421, 469, 496, 544, 576, 624, 656, 688, 720};
    static constexpr int withPsfch[] = {12, 19, 26, 36, 46, 60, 72, 84, 101, 111, 106, 116, 141, 157, 177, 201, 217, 209, 225, 253, 277, 301, 325, 357, 388, 421, 437, 453, 478};
    return psfch ? withPsfch[dataMcs] : withoutPsfch[dataMcs];
}

std::optional<Mode2Pool::Resource> Mode2Pool::select(int sender, Slot now, simtime_t deadline, bool initial, int bytes)
{
    auto& station = stations[sender];
    auto& grant = station.grant;
    // Keep the receiver's completion deadline separate from the radio report.
    // In particular, trimming before sensing could trigger a different step 5a reset.
    auto eligibleResources = [&](int repetitions, bool reevaluate, bool *preempt = nullptr) {
        auto resources = candidates(sender, now, deadline, repetitions, reevaluate, preempt);
        if (resourceCapacityEnabled)
            resources.erase(std::remove_if(resources.begin(), resources.end(), [&](const Resource& resource) {
                return bytes + bearerOverheadBytes > capacity(resource.logical);
            }), resources.end());
        if (selectionWindowMin != 0)
            resources.erase(std::remove_if(resources.begin(), resources.end(), [&](const Resource& resource) {
                return timeOf(physical(resource.logical) + 1) > deadline;
            }), resources.end());
        return resources;
    };
    if (initial && !provisioning.exceptional() && grant && (grant->remaining > 0 || (keepProbability > 0 && uniform(0, 1) < keepProbability))) {
        const int remaining = grant->remaining > 0 ? grant->remaining : newCounter();
        bool preempt = false;
        const auto eligible = eligibleResources(remaining, true, &preempt);
        const Slot next = physical(grant->next.logical);
        const bool inWindow = next >= now + selectionStart && next <= now + std::max(selectionEnd, selectionWindowMin)
                              && timeOf(next + 1) <= deadline;
        const bool keep = preemptionEnabled && grant->advertised ? inWindow && !preempt &&
                          (!resourceCapacityEnabled || bytes + bearerOverheadBytes <= capacity(grant->next.logical)) :
                          std::find(eligible.begin(), eligible.end(), grant->next) != eligible.end();
        if (keep) {
            grant->remaining = remaining;
            EV_INFO << "mode2 grant tx=" << role(sender) << " action=keep remaining=" << grant->remaining << endl;
            return grant->next;
        }
    }
    const int repetitions = initial && !provisioning.exceptional() ? newCounter() : 1;
    const auto eligible = eligibleResources(repetitions, false);
    if (eligible.empty())
        return {};
    const auto index = provisioning.exceptional() || station.preference < 0 ? intuniform(0, eligible.size() - 1) :
                       station.preference % eligible.size();
    const auto selected = eligible[index];
    if (initial) {
        EV_INFO << "mode2 grant tx=" << role(sender) << " action=" << (grant ? "reselect" : "select")
                << " remaining=" << repetitions << endl;
        grant = Grant{selected, repetitions};
    }
    return selected;
}

void Mode2Pool::traceSignaling(const Pc5Signaling& message)
{
    const char *name = message.type == Pc5Signaling::Type::Request ? "request" :
                       message.type == Pc5Signaling::Type::Accept ? "accept" :
                       message.type == Pc5Signaling::Type::Reject ? "reject" : "timeout";
    EV_INFO << "mode2 pc5s tx=" << role(message.source) << " rx=" << role(message.destination)
            << " message=" << name << " service=" << message.service << " pfi=" << message.pfi
            << " pqi=" << message.pqi << " transaction=" << message.transaction << endl;
}

Pc5Signaling Mode2Pool::wireSignaling(Pc5Signaling message)
{
    if (!serializedPc5 || message.type == Pc5Signaling::Type::Timeout) return message;
    const uint8_t type = message.type == Pc5Signaling::Type::Request ? 1 : message.type == Pc5Signaling::Type::Accept ? 2 : 3;
    Pc5Messages::Fields fields{type, stations[message.source].pc5Sequence++, uint8_t(message.service),
                              uint8_t(message.source + 1), uint8_t(message.pqi), uint8_t(type == 3 ? 111 : 0)};
    const auto bytes = Pc5Messages::encode(fields);
    const auto decoded = Pc5Messages::decode(bytes);
    if (decoded.sequence != fields.sequence || (type != 3 && decoded.service != message.service) ||
        (type == 2 && decoded.pqi != message.pqi))
        throw cRuntimeError("PC5-S message mismatch");
    EV_INFO << "mode2 pc5wire tx=" << role(message.source) << " rx=" << role(message.destination) << " bytes=";
    static const char digits[] = "0123456789abcdef";
    for (auto byte : bytes) EV_INFO << digits[byte >> 4] << digits[byte & 15];
    EV_INFO << endl;
    if (type != 3) message.service = decoded.service;
    if (type == 2) message.pqi = decoded.pqi;
    return message;
}

Pc5Signaling Mode2Pool::receiveRequest(const Pc5Signaling& request)
{
    const auto& receiver = stations.at(request.destination);
    const bool accepted = std::find(receiver.acceptedServices.begin(), receiver.acceptedServices.end(), request.service) != receiver.acceptedServices.end() &&
                          (receiver.acceptedPqi == 0 || receiver.acceptedPqi == request.pqi);
    return {accepted ? Pc5Signaling::Type::Accept : Pc5Signaling::Type::Reject,
            request.destination, request.source, request.service, request.pfi, request.pqi, request.transaction};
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
    if (station.service == 0) {
        emit(droppedSignal, 1L);
        EV_INFO << "mode2 drop tx=" << role(sender) << " tree=" << packet->getTreeId() << " reason=noService" << endl;
        return;
    }
    if (serializedPc5 && !Pc5Messages::validPqi(station.pqi))
        throw cRuntimeError("Unsupported PC5-S PQI for serialized profile");
    if (station.pending || (!resourceCapacityEnabled && packet->getDataLength() > B(maxPayloadBytes))) {
        emit(droppedSignal, 1L);
        EV_INFO << "mode2 drop tx=" << role(sender) << " tree=" << packet->getTreeId()
                << " reason=" << (station.pending ? "busyHarqProcess" : "transportBlockSize") << endl;
        return;
    }
    // Requests to the other two stations run concurrently. Their round trip
    // consumes the original packet budget, including when a peer never replies.
    const auto deadline = simTime() + packetDelayBudget;
    bool requested = false;
    ++station.transaction;
    for (int receiver = 0; receiver < STATION_COUNT; ++receiver) {
        if (receiver == sender || station.peers[receiver]) continue;
        Pc5Signaling request{Pc5Signaling::Type::Request, sender, receiver, station.service, 1, station.pqi, station.transaction};
        traceSignaling(request);
        request = wireSignaling(request);
        station.responses[receiver] = receiveRequest(request);
        EV_INFO << "mode2 negotiation tx=" << role(sender) << " rx=" << role(receiver)
                << " service=" << station.service << " message=request" << endl;
        requested = true;
    }
    if (requested && (serviceResponseDelay > SIMTIME_ZERO || serviceResponseLoss)) {
        if (!station.serviceTimer)
            station.serviceTimer = new cMessage("serviceResponse", sender);
        station.pending = true;
        station.awaitingResponse = std::move(owned);
        station.serviceDeadline = deadline;
        scheduleAfter(serviceResponseLoss ? packetDelayBudget : std::min(serviceResponseDelay, packetDelayBudget), station.serviceTimer);
        return;
    }
    admit(sender, std::move(owned), deadline);
}

void Mode2Pool::admit(int sender, std::unique_ptr<Packet> owned, simtime_t deadline)
{
    auto& station = stations[sender];
    auto packet = owned.get();
    for (int receiver = 0; receiver < STATION_COUNT; ++receiver) {
        if (receiver == sender || station.peers[receiver]) continue;
        if (!station.responses[receiver])
            throw cRuntimeError("Missing Mode 2 signaling response");
        auto response = *station.responses[receiver];
        station.responses[receiver].reset();
        response = wireSignaling(response);
        if (response.transaction != station.transaction || response.source != receiver || response.destination != sender ||
            response.service != station.service || response.pfi != 1 || response.pqi != station.pqi)
            throw cRuntimeError("Mismatched Mode 2 signaling response");
        const bool accepted = response.type == Pc5Signaling::Type::Accept;
        traceSignaling(response);
        EV_INFO << "mode2 negotiation tx=" << role(receiver) << " rx=" << role(sender)
                << " service=" << station.service << " message=" << (accepted ? "accept" : "reject") << endl;
        EV_INFO << "mode2 service tx=" << role(sender) << " rx=" << role(receiver)
                << " service=" << station.service << " action=" << (accepted ? "established" : "rejected") << endl;
        station.peers[receiver] = accepted;
    }
    if (provisioning.blocked()) {
        emit(droppedSignal, 1L);
        EV_INFO << "mode2 drop tx=" << role(sender) << " tree=" << packet->getTreeId() << " reason=noNetworkPool" << endl;
        return;
    }
    auto resource = select(sender, slotOf(simTime()), deadline, true, B(packet->getDataLength()).get());
    if (!resource) {
        emit(droppedSignal, 1L);
        EV_INFO << "mode2 drop tx=" << role(sender) << " tree=" << packet->getTreeId() << " reason=noCandidate" << endl;
        return;
    }
    station.pending = true;
    auto transport = std::make_shared<Transport>(Transport{std::move(owned), sender, deadline});
    scheduleAttempt(transport, *resource, 0);
    // Slot work runs at the end of the indicated slot. Never schedule a check in the past.
    const Slot reviewSlot = physical(resource->logical) - lateCheckSlots;
    if (!provisioning.exceptional() && lateCheckSlots && timeOf(reviewSlot) > simTime() && (!station.grant->advertised || preemptionEnabled))
        work[reviewSlot - 1].reviews.push_back(sender);
}

void Mode2Pool::review(int sender, Slot now)
{
    auto& station = stations[sender];
    auto& grant = *station.grant;
    const Slot scheduledSlot = physical(grant.next.logical);
    auto& scheduled = work.at(scheduledSlot);
    auto& pending = scheduled.data;
    auto attempt = std::find_if(pending.begin(), pending.end(), [sender](const Attempt& item) {
        return item.transport->sender == sender;
    });
    if (attempt == pending.end())
        throw cRuntimeError("Missing Mode 2 transmission at late check");
    auto transport = attempt->transport;
    bool preempt = false;
    auto eligible = candidates(sender, now, transport->deadline, grant.remaining, grant.advertised, &preempt);
    if (resourceCapacityEnabled)
        eligible.erase(std::remove_if(eligible.begin(), eligible.end(), [&](const Resource& resource) {
            return B(transport->packet->getDataLength()).get() + bearerOverheadBytes > capacity(resource.logical);
        }), eligible.end());
    bool replace = grant.advertised ? preempt || (resourceCapacityEnabled &&
                   B(transport->packet->getDataLength()).get() + bearerOverheadBytes > capacity(grant.next.logical)) : std::find(eligible.begin(), eligible.end(), grant.next) == eligible.end();
    EV_INFO << "mode2 review tx=" << role(sender) << " now=" << now << " advertised=" << grant.advertised
            << " replace=" << replace << endl;
    if (!replace)
        return;

    pending.erase(attempt);
    // An abandoned slot must not keep the old pool busy after a late move.
    if (pending.empty() && scheduled.feedback.empty() && scheduled.reviews.empty())
        work.erase(scheduledSlot);
    eligible.erase(std::remove_if(eligible.begin(), eligible.end(), [&](const Resource& resource) {
        return timeOf(physical(resource.logical) + 1) > transport->deadline;
    }), eligible.end());
    if (eligible.empty()) {
        station.grant.reset();
        finishTransport(*transport);
        return;
    }
    const auto index = station.preference < 0 ? intuniform(0, eligible.size() - 1) :
                       station.preference % eligible.size();
    grant.next = eligible[index];
    grant.advertised = false;
    scheduleAttempt(transport, grant.next, 0);
}

void Mode2Pool::scheduleAttempt(const std::shared_ptr<Transport>& transport, Resource resource, int number)
{
    const auto slot = physical(resource.logical);
    work[slot].data.push_back({transport, resource.subchannel, number});
    EV_INFO << "mode2 selected tx=" << role(transport->sender) << " tree=" << transport->packet->getTreeId()
            << " attempt=" << number << " physical=" << slot << " logical=" << resource.logical
            << " subchannel=" << resource.subchannel << " startRb=" << poolStartRb + 10 * resource.subchannel;
    if (resourceCapacityEnabled)
        EV_INFO << " capacityBytes=" << capacity(resource.logical) << " mcs=" << dataMcs;
    EV_INFO << endl;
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
    for (int sender : slot.reviews)
        review(sender, physical + 1);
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
        const bool reserve = attempt.number == 0 && !provisioning.exceptional();
        if (provisioning.exceptional())
            station.grant->remaining = 0;
        if (reserve) {
            --station.grant->remaining;
            station.grant->next.logical += period(sender);
            station.grant->advertised = true;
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

        // Serialize once per air attempt, then consume decoded fields at each receiver.
        const Pc5Sci1 sci1{uint8_t(station.priority), uint8_t(dataMcs), 0,
                           uint16_t(reserve ? (sender == COMPETITOR ? competitorMs : reservationMs) : 0),
                           uint16_t(subchannels), uint8_t(attempt.subchannel), 1, 2};
        const Pc5Sci2 sci2{0, uint8_t(attempt.number == 0), 0, uint8_t(sender),
                           uint16_t(feedbackEnabled ? target(sender) : 65535),
                           uint8_t(feedbackEnabled), uint8_t(feedbackEnabled ? 2 : 0), 0};
        const auto firstBytes = sci1.encode();
        const auto secondBytes = sci2.encode();
        const bool psfchBit = feedbackEnabled && feedbackPeriod != 1;
        const auto firstWire = Pc5SciBits::encodeFirst({sci1.priority, sci1.periodMs, sci1.mcs, sci1.start}, subchannels, psfchBit, logicalSlot % physicalIndices.size() % feedbackPeriod == 0);
        const auto secondWire = Pc5SciBits::encodeSecond({sci2.harq, sci2.ndi, sci2.rv, sci2.source, sci2.destination, sci2.feedback, sci2.cast, sci2.csi});
        EV_INFO << "mode2 scibits tx=" << role(sender) << " first=";
        static const char digits[] = "0123456789abcdef";
        for (unsigned i = 0; i < (firstWire.pos + 7) / 8; ++i) EV_INFO << digits[firstWire.bytes[i] >> 4] << digits[firstWire.bytes[i] & 15];
        EV_INFO << " firstBits=" << firstWire.pos << " second=";
        for (unsigned i = 0; i < (secondWire.pos + 7) / 8; ++i) EV_INFO << digits[secondWire.bytes[i] >> 4] << digits[secondWire.bytes[i] & 15];
        EV_INFO << " secondBits=" << secondWire.pos << endl;
        EV_INFO << "mode2 sci tx=" << role(sender) << " first=";
        static const char hex[] = "0123456789abcdef";
        for (auto byte : firstBytes) EV_INFO << hex[byte >> 4] << hex[byte & 15];
        EV_INFO << " second=";
        for (auto byte : secondBytes) EV_INFO << hex[byte >> 4] << hex[byte & 15];
        EV_INFO << endl;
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
            const bool monitored = receiveSlots.empty() || receiveSlots[physical % cycleSlots];
            const bool control = monitored && !busy[receiver] && sinr >= controlThreshold;
            const bool secondStage = control && sinr >= secondStageThreshold;
            const auto wire1 = Pc5SciBits::decodeFirst(firstWire, subchannels, feedbackEnabled && feedbackPeriod != 1, attempt.subchannel);
            const auto wire2 = Pc5SciBits::decodeSecond(secondWire);
            const bool addressed = (wire2.destination == 65535 || receiver == wire2.destination) &&
                                   station.peers[receiver];
            const auto rsrp = receivedDbm - decibels(SUBCHANNEL_SUBCARRIERS);
            if (control && wire1.period != 0)
                stations[receiver].observations.push_back({physical, {logicalSlot, int(wire1.start)},
                                                          int(wire1.priority), int(physicalIndices.size() * wire1.period / CYCLE_MS), rsrp});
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
                    << " monitored=" << int(monitored) << " halfDuplex=" << busy[receiver] << " distanceM=" << distance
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
            auto resource = select(sender, physical + 1, transport.deadline, false, B(transport.packet->getDataLength()).get());
            if (resource) {
                scheduleAttempt(feedback.attempt.transport, *resource, feedback.attempt.number + 1);
                continue;
            }
        }
        finishTransport(transport);
    }
}

} // namespace inet
