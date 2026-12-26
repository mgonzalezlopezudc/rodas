//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.linklayer.ieee80211.itsg5;

import inet.linklayer.ieee80211.mac.rateselection.QosRateSelection;

//
// Chooses a transmission mode for ITS-G5 profile 2.
//
// When ~ItsG5TransmissionReq specifies `ITS_G5_NON_NGV_10` the sender uses the
// configured legacy 10 MHz data mode. In the extended build, a request-to-send
// (RTS) frame protecting that data also uses a legacy format so the same peer
// can decode it.
//
// For a next-generation vehicular (NGV) request, the module keeps the chosen
// modulation and coding scheme and applies `midamblePeriodicity`. This sets the
// spacing of training symbols within the transmission.
//
// @see ~ItsG5TransmissionReq, ~ItsG5Interface, ~ItsG5Mac, ~QosRateSelection
//
simple ItsG5RateSelection extends QosRateSelection
{
    double legacyDataBitrate @unit(bps) = default(6Mbps); // IEEE 802.11p 10 MHz OFDM bitrate used for `ITS_G5_NON_NGV_10` transmissions.
    @class(ItsG5RateSelection);
    @display("i=rodas/itsg5_dcc");
}
