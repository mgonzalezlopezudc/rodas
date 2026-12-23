// SPDX-License-Identifier: LGPL-3.0-or-later

import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211PhyHeader;

namespace inet::physicallayer;

// IEEE Std 802.11-2024, 32.3.8.5–32.3.8.8 and Table 32-10.
// RL-SIG and RNGV-SIG repeat the respective values. The inherited lengthField
// carries the MPDU length for the packet-level model and is separate from L-SIG.
class Ieee80211NgvPhyHeader extends Ieee80211PhyHeader
{
    chunkLength = B(14); // Four 24-bit SIGNAL fields followed by SERVICE.
    uint8_t legacyRate @bit(4);
    bool legacyReserved = false;
    uint16_t legacyLength @bit(12);
    bool legacyParity;
    uint8_t legacyTail @bit(6) = 0;
    uint8_t phyVersion @bit(2) = 0;
    bool bandwidth = false;
    uint8_t mcs @bit(4);
    bool twoSpatialStreams = false;
    uint8_t midamblePeriodicity @bit(2);
    bool shortLtf = false;
    bool extraSymbol;
    bool ltfRepetition = false;
    bool reserved = true;
    uint8_t crc @bit(4);
    uint8_t tail @bit(6) = 0;
    uint16_t service = 0;
}
