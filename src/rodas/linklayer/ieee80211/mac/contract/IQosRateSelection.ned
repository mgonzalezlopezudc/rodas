//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.linklayer.ieee80211.mac.contract;

//
// Names the quality-of-service (QoS) rate selection interface in the
// RODAS NED package. This declaration has no parameters or gates.
//
// To follow the radio mode selected for an outgoing ITS-G5 frame, start at
// ~ItsG5RateSelection. The MAC calls the rate selection policy in C++.
//
moduleinterface IQosRateSelection
{
    parameters:
        @display("i=rodas/itsg5_dcc");
}
