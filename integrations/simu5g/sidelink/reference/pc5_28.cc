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
    NrSlSciF1aHeader a;
    a.SetPriority(3); a.SetMcs(5); a.SetSciStage2Format(0);
    a.SetSlResourceReservePeriod(100); a.SetTotalSubChannels(2);
    a.SetIndexStartSubChannel(0); a.SetLengthSubChannel(1); a.SetSlMaxNumPerReserve(2);
    dump(a);
    NrSlSciF2aHeader b;
    b.SetHarqId(0); b.SetNdi(1); b.SetRv(0); b.SetSrcId(0); b.SetDstId(65535);
    b.SetHarqFbIndicator(0); b.SetHarqFeedbackIndicator(0); b.SetCastType(0); b.SetCsiReq(0);
    dump(b);
}
