//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.linklayer.ieee80211.itsg5;

import inet.linklayer.ieee80211.mac.Ieee80211Mac;

//
// Delivers one copy of a repeated legacy frame on ITS-G5 profile 2.
//
// ~ItsG5Tx can send a group-addressed legacy frame several times in one
// exchange. A receiver may decode more than one copy. The MAC recognizes
// repetitions separated by a short interframe space (SIFS) using the
// transmitter, receiver, sequence number, fragment number and traffic
// identifier. It suppresses later copies before delivery to the upper layer.
//
// @see ~ItsG5Tx, ~ItsG5Interface, ~ItsG5RateSelection, ~Ieee80211Mac
//
module ItsG5Mac extends Ieee80211Mac
{
    parameters:
        @class(ItsG5Mac);
        @display("i=rodas/itsg5_mac");
        tx.typename = "ItsG5Tx"; // Uses the ITS-G5 transmitter supporting non-NGV duration signaling and repetitions.
}
