//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.linklayer.ieee80211.itsg5;

import inet.linklayer.ieee80211.mac.Tx;

//
// Sends profile 2 data and optional repetitions for legacy receivers (IEEE
// 802.11-2024, 31.2 and 32.2.5.2).
//
// The transmitter adjusts the MAC Duration/ID field for compatibility. If
// ~ItsG5TransmissionReq requests repetitions of a group-addressed legacy frame,
// it sends the copies a short interframe space (SIFS) apart and marks each with
// ~ItsG5RepetitionTag.
//
// @see ~ItsG5Mac, ~ItsG5TransmissionReq, ~ItsG5RepetitionTag, ~Tx
//
simple ItsG5Tx extends Tx
{
    @class(ItsG5Tx);
    @display("i=rodas/itsg5_mac");
}
