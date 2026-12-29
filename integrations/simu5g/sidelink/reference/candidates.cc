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

// The reference fixture runs at numerology 0, with one slot per subframe.
SfnSf
Slot(uint64_t physicalSlot)
{
    return SfnSf(physicalSlot / 10, physicalSlot % 10, 0, 0);
}

Ptr<NrSlCommResourcePool>
MakePool(const std::string& bitmap, int thresholdDbm)
{
    auto factory = CreateObject<NrSlPreconfigurationFactory>();
    // Repeat the same pattern over a multiple of the ten-slot, all-UL TDD cycle.
    std::string timeResource;
    do
    {
        timeResource += bitmap;
    } while (timeResource.size() % 10 != 0);
    factory->SetAttribute("Numerology", UintegerValue(0));
    factory->SetAttribute("TimeResource", StringValue(timeResource));
    factory->SetAttribute("ThresRsrp", IntegerValue(thresholdDbm));
    factory->SetAttribute("ResourceReservePeriodList", StringValue("100"));
    constexpr double CENTER_FREQUENCY_HZ = 5.9e9;
    constexpr double BANDWIDTH_HZ = 4e6;
    const auto preconfig = factory->Create(CENTER_FREQUENCY_HZ, BANDWIDTH_HZ);
    const auto& bwp = preconfig.slPreconfigFreqInfoList[0].slBwpList[0];
    const auto& config = bwp.slBwpPoolConfigCommonNr.slTxPoolSelectedNormal[0].slResourcePool;
    const std::vector<LteNrTddSlotType> tdd(10, LteNrTddSlotType::UL);
    auto physicalPool = NrSlUeRrc::GetPhysicalSlPool(config.slTimeResource, tdd);
    auto pool = CreateObject<NrSlCommResourcePool>();
    pool->SetNrSlBwpConfigMap({{0, bwp}});
    pool->SetNrSlPhysicalPoolMap({{0, {{0, physicalPool}}}});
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
            (bitmap != "1" && bitmap != "1000") || priority < 1 || priority > 8)
        {
            throw std::runtime_error("Expected a supported pool, selection window and priority");
        }
        auto mac = CreateObject<NrSlUeMac>();
        mac->SetAttribute("T1", UintegerValue(t1));
        mac->SetAttribute("T2", UintegerValue(t2));
        mac->SetAttribute("ResourcePercentage", UintegerValue(20));
        if (!mac->TraceConnectWithoutContext("SensingAlgorithm", MakeCallback(&PrintReport)))
        {
            throw std::runtime_error("Could not connect to SensingAlgorithm");
        }

        std::list<SensingData> sensing;
        std::list<SfnSf> history;
        std::string kind;
        while (input >> kind)
        {
            uint64_t slot;
            if (!(input >> slot))
            {
                throw std::runtime_error("Expected a physical slot number");
            }
            if (kind == "tx")
            {
                history.push_back(Slot(slot));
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
            sensing.emplace_back(Slot(slot),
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
        const auto currentSlot = Slot(now);
        // The normal MAC expires old entries as slots advance. This driver calls
        // the same expiry routines before invoking the selector at one slot.
        mac->RemoveOldSensingData(currentSlot, SENSING_WINDOW_SLOTS, sensing, 0);
        mac->RemoveOldTransmitHistory(currentSlot, SENSING_WINDOW_SLOTS, history, 0);
        NrSlUeMac::NrSlSelectionParams selectionParams{};
        static_cast<void>(mac->GetCandidateResourcesPrivate(currentSlot,
                                                            txParams,
                                                            selectionParams,
                                                            MakePool(bitmap, thresholdDbm),
                                                            MilliSeconds(1),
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
