//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.linklayer.ieee80211.itsg5;

import inet.common.SimpleModule;

//
// Measures the fraction of each 100 ms window occupied by qualifying incoming
// signals for ITS-G5 profile 1 (ETSI EN 303 797).
//
// An IEEE 802.11 signal on the configured 10 MHz channel counts if its received
// power exceeds -85 dBm. Overlapping signals count only once. Even a frame
// addressed to another station, or one the radio cannot decode, can occupy the
// channel. Disable arrival filters on the scalar medium so it reports these
// signals.
//
// When the radio is off or asleep the measurement is unavailable (`NaN`).
//
// @see ~ItsG5Interface, ~ItsG5Dcc, ~ItsG5RadioEnvironmentMeasurement
//
simple ItsG5LocalBusyRatio extends SimpleModule
{
    parameters:
        string radioModule = default("^.radio"); // Module path to the observed IEEE 802.11 scalar radio.
        @class(ItsG5LocalBusyRatio);
        @display("i=rodas/itsg5_cbr");
        @signal[localChannelBusyRatio](type=double); // Measured local CBR in [0, 1] per 100 ms window, or NaN when unavailable.
        @statistic[localChannelBusyRatio](record=vector; interpolationmode=sample-hold); // Recorded local channel busy ratio time series.
}
