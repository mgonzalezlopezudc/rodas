//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.linklayer.ieee80211.itsg5;

import inet.linklayer.ieee80211.llc.Ieee80211LlcLpd;

//
// Chooses the link header for an ITS-G5 profile 2 packet.
//
// The logical link control layer reads ~ItsG5TransmissionReq or adds the tag
// when absent. An NGV frame uses the EtherType in ~Ieee802EpdHeader. A legacy
// 10 MHz frame uses the IEEE 802.2 LLC/SNAP header. Only a group-addressed
// legacy frame can request repetitions.
//
// At the receiver ~Ieee80211ModeInd identifies the radio format so the module
// can remove the corresponding header.
//
// @see ~ItsG5TransmissionReq, ~ItsG5Interface, ~ItsG5RateSelection, ~Ieee80211LlcLpd
//
simple ItsG5Llc extends Ieee80211LlcLpd
{
    parameters:
        int legacyEtherType = default(-1); // EtherType whose packets default to `ITS_G5_NON_NGV_10` when no ~ItsG5TransmissionReq tag is present (-1 disables).
        @class(ItsG5Llc);
        @display("i=rodas/itsg5_mac");
}
