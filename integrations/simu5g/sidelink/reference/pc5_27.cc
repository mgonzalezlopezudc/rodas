// SPDX-License-Identifier: LGPL-3.0-or-later
// Query all table 1 MCS values for the bounded ten-PRB pool profile.
#include "ns3/nr-sl-comm-resource-pool.h"
#include <iostream>
using namespace ns3;
int main()
{
    auto pool = CreateObject<NrSlCommResourcePool>();
    for (bool feedback : {false, true}) {
        NrSlCommResourcePool::SlotInfo slot(10, 0, 2, 2, feedback ? 8 : 11,
                                           feedback, 10, 2, 0, 0);
        for (int mcs = 0; mcs <= 28; ++mcs)
            std::cout << feedback << ' ' << mcs << ' '
                      << pool->GetTransportBlockSize(slot, mcs, 1, 1) << '\n';
    }
}
