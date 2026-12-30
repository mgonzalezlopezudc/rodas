// SPDX-License-Identifier: LGPL-3.0-or-later
// Query the pinned 5G-LENA simulator header encoders; output raw bytes.
#include "ns3/nr-sl-sci-f1a-header.h"
#include "ns3/nr-sl-sci-f2a-header.h"
#include "ns3/packet.h"
#include <cstdio>
using namespace ns3;
static void dump(const Header& header) {
    auto p = Create<Packet>(); p->AddHeader(header);
    uint8_t bytes[64]; auto n = p->CopyData(bytes, sizeof(bytes));
    for (unsigned i = 0; i < n; ++i) std::printf("%02x", bytes[i]);
    std::printf("\n");
}
int main() {
    for (unsigned channels : {1u, 2u}) for (unsigned priority : {1u, 3u, 8u}) {
        NrSlSciF1aHeader a;
        a.SetPriority(priority); a.SetMcs(priority == 8 ? 28 : 5); a.SetSciStage2Format(0);
        a.SetSlResourceReservePeriod(priority == 1 ? 0 : 100); a.SetTotalSubChannels(channels);
        a.SetIndexStartSubChannel(channels - 1); a.SetLengthSubChannel(1); a.SetSlMaxNumPerReserve(2);
        dump(a);
    }
    for (unsigned feedback : {0u, 1u}) {
        NrSlSciF2aHeader b;
        b.SetHarqId(0); b.SetNdi(1); b.SetRv(0); b.SetSrcId(0); b.SetDstId(feedback ? 2 : 65535);
        b.SetHarqFbIndicator(feedback); b.SetHarqFeedbackIndicator(feedback); b.SetCastType(feedback ? 2 : 0); b.SetCsiReq(0);
        dump(b);
    }
}
