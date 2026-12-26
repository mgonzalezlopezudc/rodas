//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.linklayer.ieee80211.itsg5;

import inet.common.SimpleModule;

//
// Measures channel use for an ITS-G5 profile 2 station (IEEE 802.11-2024,
// 6.5.27 and 31.6).
//
// Over each 100 ms window, count time when the radio is transmitting, receiving
// or sensing a busy channel. The result is an integer percentage and the same
// value divided by 100. For instance, 35 ms gives 35 and 0.35. This measure
// includes the station's own transmissions.
//
// @see ~ItsG5Interface, ~ItsG5Dcc, ~ItsG5LocalBusyRatio
//
simple ItsG5RadioEnvironmentMeasurement extends SimpleModule
{
    parameters:
        string radioModule = default("^.radio"); // Module path to the observed IEEE 802.11 radio.
        @class(ItsG5RadioEnvironmentMeasurement);
        @display("i=rodas/itsg5_cbr");
        @signal[channelBusyPercentage](type=long); // Integer channel busy percentage [0, 100] emitted every 100 ms.
        @signal[localChannelBusyRatio](type=double); // Normalized local CBR in [0, 1] emitted every 100 ms (NaN when unavailable).
        @statistic[channelBusyPercentage](record=vector); // Recorded time series of integer channel busy percentage.
        @statistic[localChannelBusyRatio](record=vector); // Recorded time series of normalized local channel busy ratio.
}
