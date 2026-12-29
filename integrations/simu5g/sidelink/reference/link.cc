// SPDX-License-Identifier: GPL-2.0-only
// Probe the pinned 5G-LENA and ns-3 link abstractions without their test suites.
#include "ns3/constant-position-mobility-model.h"
#include "ns3/double.h"
#include "ns3/nr-sl-comm-resource-pool.h"
#include "ns3/nr-sl-static-error-model.h"
#include "ns3/propagation-loss-model.h"

#include <iomanip>
#include <iostream>

using namespace ns3;

int
main()
{
    auto pool = CreateObject<NrSlCommResourcePool>();
    auto error = CreateObject<NrSlStaticErrorModel>();
    auto tx = CreateObject<ConstantPositionMobilityModel>();
    auto rx = CreateObject<ConstantPositionMobilityModel>();
    auto friis = CreateObject<FriisPropagationLossModel>();
    friis->SetAttribute("Frequency", DoubleValue(5.9e9));

    std::cout << std::setprecision(10);
    for (double distance : {50.0, 100.0, 200.0, 400.0})
    {
        rx->SetPosition({distance, 0, 0});
        std::cout << "power " << distance << ' ' << friis->CalcRxPower(20, tx, rx) << '\n';
    }

    constexpr uint16_t rbPerSubchannel = 10;
    constexpr uint8_t mcsTable = 1;
    for (bool hasPsfch : {false, true})
    {
        const uint16_t psschSymbols = hasPsfch ? 8 : 11;
        NrSlCommResourcePool::SlotInfo slot(10, 0, 2, 2, psschSymbols, hasPsfch,
                                           rbPerSubchannel, 2, 0, 0);
        for (uint8_t mcs : {0, 4, 5, 6, 14})
        {
            for (uint16_t subchannels : {1, 2})
            {
                auto bytes = pool->GetTransportBlockSize(slot, mcs, subchannels, mcsTable);
                std::cout << "tbs " << hasPsfch << ' ' << +mcs << ' ' << subchannels << ' '
                          << bytes << '\n';
            }
        }
    }

    // Use the example's data MCS and the SCI MCS used by its spectrum PHY.
    // The static model uses the same curves for all supported numerologies.
    NrSlCommResourcePool::SlotInfo slot(10, 0, 2, 2, 11, false, rbPerSubchannel, 2, 0, 0);
    const auto bytes = pool->GetTransportBlockSize(slot, 14, 1, mcsTable);
    for (double sinr : {-4.0, 0.0, 2.0, 6.0, 6.85088, 10.0, 14.0})
    {
        std::cout << "error " << sinr << ' ' << error->GetSci1ErrorRate(0, 0, sinr) << ' '
                  << error->GetSci2ErrorRate(0, 0, sinr) << ' '
                  << error->GetUnconditionalTbler(14, 0, 1, sinr, bytes, rbPerSubchannel) << ' '
                  << error->GetUnconditionalTbler(14, 0, 2, sinr, bytes, rbPerSubchannel) << '\n';
    }
}
