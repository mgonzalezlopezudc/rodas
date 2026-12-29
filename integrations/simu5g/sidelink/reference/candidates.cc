// SPDX-License-Identifier: GPL-2.0-only
// Standalone driver for the pinned 5G-LENA selector.
#include "ns3/integer.h"
#include "ns3/nr-sl-comm-resource-pool.h"
#include "ns3/nr-sl-preconfiguration-factory.h"
#include "ns3/nr-sl-ue-mac.h"
#include "ns3/nr-sl-ue-rrc.h"
#include "ns3/nstime.h"
#include "ns3/string.h"
#include "ns3/uinteger.h"

#include <iostream>
#include <list>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

namespace
{
using namespace ns3;

constexpr uint8_t SUBCHANNELS = 2;
constexpr uint16_t RESERVATION_MS = 100;
constexpr uint16_t SENSING_WINDOW_SLOTS = 100;
constexpr uint8_t NO_RETRANSMISSION = std::numeric_limits<uint8_t>::max();

struct Profile
{
    unsigned mu = 0;
    unsigned retained = 20;
    unsigned feedbackPeriod = 0;
    unsigned gap = 2;
    std::vector<int> thresholds;
};
SfnSf
Slot(uint64_t physicalSlot, unsigned mu)
{
    const unsigned scale = 1u << mu;
    return SfnSf(physicalSlot / scale / 10, physicalSlot / scale % 10, physicalSlot % scale, mu);
}

Ptr<NrSlCommResourcePool>
MakePool(const std::string& bitmap, int thresholdDbm, const Profile& profile, uint8_t bwpId)
{
    auto factory = CreateObject<NrSlPreconfigurationFactory>();
    // Repeat the same pattern over a multiple of the ten-slot, all-UL TDD cycle.
    std::string timeResource;
    do
    {
        timeResource += bitmap;
    } while (timeResource.size() % 10 != 0);
    factory->SetAttribute("Numerology", UintegerValue(profile.mu));
    factory->SetAttribute("TimeResource", StringValue(timeResource));
    factory->SetAttribute("ThresRsrp", IntegerValue(thresholdDbm));
    if (!profile.thresholds.empty())
    {
        factory->SetThresRsrpList(profile.thresholds);
    }
    factory->SetAttribute("PsfchPeriod", UintegerValue(profile.feedbackPeriod));
    factory->SetAttribute("MinTimeGapPsfch", UintegerValue(profile.gap));
    factory->SetAttribute("ResourceReservePeriodList", StringValue("100"));
    constexpr double CENTER_FREQUENCY_HZ = 5.9e9;
    constexpr double BANDWIDTH_HZ = 4e6;
    const auto preconfig = factory->Create(CENTER_FREQUENCY_HZ, BANDWIDTH_HZ * (1u << profile.mu));
    const auto& bwp = preconfig.slPreconfigFreqInfoList[0].slBwpList[0];
    const auto& config = bwp.slBwpPoolConfigCommonNr.slTxPoolSelectedNormal[0].slResourcePool;
    const std::vector<LteNrTddSlotType> tdd(10, LteNrTddSlotType::UL);
    auto physicalPool = NrSlUeRrc::GetPhysicalSlPool(config.slTimeResource, tdd);
    auto pool = CreateObject<NrSlCommResourcePool>();
    pool->SetNrSlBwpConfigMap({{bwpId, bwp}});
    pool->SetNrSlPhysicalPoolMap({{bwpId, {{0, physicalPool}}}});
    pool->SetNrSlSchedulingType(NrSlCommResourcePool::UE_SELECTED);
    pool->SetTddPattern(tdd);
    return pool;
}

void
PrintReport(const NrSlUeMac::SensingTraceReport& report)
{
    std::cout << "report " << report.m_sfn.Normalize() << ' ' << report.m_t0 << ' '
              << +report.m_tProc0 << ' ' << +report.m_t1 << ' ' << report.m_t2 << ' '
              << report.m_initialCandidateResourcesSize << ' ' << report.m_step5aReset << ' '
              << report.m_rsrpThresholdIncrease << ' ' << report.m_candidates.size() << '\n';
    for (const auto& candidate : report.m_initialCandidates)
    {
        std::cout << "initial " << candidate.sfn.Normalize() << ' ' << +candidate.slSubchannelStart
                  << '\n';
    }
    for (const auto& candidate : report.m_candidates)
    {
        std::cout << "candidate " << candidate.sfn.Normalize() << ' '
                  << +candidate.slSubchannelStart << '\n';
    }
    for (const auto& sensed : report.m_sensingData)
    {
        std::cout << "sci " << sensed.sfn.Normalize() << ' ' << +sensed.sbChStart << '\n';
    }
    for (const auto& transmission : report.m_transmitHistory)
    {
        std::cout << "tx " << transmission.Normalize() << '\n';
    }
}
} // namespace

// 5G-LENA grants this class friend access to the MAC selector. The standalone
// executable links the NR library and never loads the upstream test library.
class NrSlSensingTestCase
{
  public:
    static void Run(std::istream& input)
    {
        std::string bitmap;
        uint64_t now;
        uint16_t t1;
        uint16_t t2;
        uint16_t packetDelayBudgetMs;
        uint16_t repetitions;
        int thresholdDbm;
        unsigned priority;
        if (!(input >> bitmap >> now >> t1 >> t2 >> packetDelayBudgetMs >> repetitions >>
              thresholdDbm >> priority) ||
            (bitmap != "1" && bitmap != "1000" && bitmap != "11001" && bitmap != "11101") || priority < 1 || priority > 8)
        {
            throw std::runtime_error("Expected a supported pool, selection window and priority");
        }
        auto mac = CreateObject<NrSlUeMac>();
        mac->SetAttribute("T1", UintegerValue(t1));
        mac->SetAttribute("T2", UintegerValue(t2));
        Profile profile;
        if (!mac->TraceConnectWithoutContext("SensingAlgorithm", MakeCallback(&PrintReport)))
        {
            throw std::runtime_error("Could not connect to SensingAlgorithm");
        }

        std::list<SensingData> sensing;
        std::list<SfnSf> history;
        std::string kind;
        while (input >> kind)
        {
            if (kind == "profile")
            {
                if (!history.empty() || !sensing.empty() ||
                    !(input >> profile.mu >> profile.retained >> profile.feedbackPeriod >> profile.gap)
                    || profile.mu > 2)
                {
                    throw std::runtime_error("Expected profile before history");
                }
                profile.thresholds.resize(64);
                for (auto& threshold : profile.thresholds)
                {
                    if (!(input >> threshold))
                    {
                        throw std::runtime_error("Expected 64 priority thresholds");
                    }
                }
                continue;
            }
            uint64_t slot;
            if (!(input >> slot))
            {
                throw std::runtime_error("Expected a physical slot number");
            }
            if (kind == "tx")
            {
                history.push_back(Slot(slot, profile.mu));
                continue;
            }
            unsigned start;
            unsigned sensedPriority;
            double rsrpDbm;
            if (kind != "sci" || !(input >> start >> sensedPriority >> rsrpDbm) ||
                start >= SUBCHANNELS || sensedPriority < 1 || sensedPriority > 8)
            {
                throw std::runtime_error("Expected a transmit-history or sensed-SCI record");
            }
            sensing.emplace_back(Slot(slot, profile.mu),
                                 RESERVATION_MS,
                                 1,
                                 start,
                                 sensedPriority,
                                 rsrpDbm,
                                 NO_RETRANSMISSION,
                                 NO_RETRANSMISSION,
                                 NO_RETRANSMISSION,
                                 NO_RETRANSMISSION);
        }
        if (!input.eof())
        {
            throw std::runtime_error("Could not read the sensing input");
        }
        NrSlUeMac::NrSlTransmissionParams txParams{static_cast<uint8_t>(priority),
                                                   MilliSeconds(packetDelayBudgetMs),
                                                   1,
                                                   MilliSeconds(RESERVATION_MS),
                                                   repetitions};
        if (profile.feedbackPeriod)
        {
            // A standalone MAC has no PHY provider. Register its pool under
            // the BWP key the MAC reports in this setup.
            mac->m_slTxPool = MakePool(bitmap, thresholdDbm, profile, mac->GetBwpId());
            mac->m_poolId = 0;
            const auto occasion = mac->GetPsfchOccasionSlot(Slot(now, profile.mu));
            std::cout << "feedback " << occasion << '\n';
            return;
        }
        auto pool = MakePool(bitmap, thresholdDbm, profile, 0);
        mac->SetAttribute("ResourcePercentage", UintegerValue(profile.retained));
        const auto currentSlot = Slot(now, profile.mu);
        const auto scale = 1u << profile.mu;
        // The normal MAC expires old entries as slots advance. This driver calls
        // the same expiry routines before invoking the selector at one slot.
        mac->RemoveOldSensingData(currentSlot, SENSING_WINDOW_SLOTS * scale, sensing, 0);
        mac->RemoveOldTransmitHistory(currentSlot, SENSING_WINDOW_SLOTS * scale, history, 0);
        NrSlUeMac::NrSlSelectionParams selectionParams{};
        static_cast<void>(mac->GetCandidateResourcesPrivate(currentSlot,
                                                            txParams,
                                                            selectionParams,
                                                            pool,
                                                            MicroSeconds(1000 / scale),
                                                            0,
                                                            0,
                                                            0,
                                                            SUBCHANNELS,
                                                            sensing,
                                                            history));
        mac->Dispose();
    }
};

int
main()
{
    try
    {
        NrSlSensingTestCase::Run(std::cin);
        return 0;
    }
    catch (const std::exception& error)
    {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
