// SPDX-License-Identifier: LGPL-3.0-or-later

package rodas.linklayer.ieee80211.itsg5;

import inet.linklayer.ieee80211.mac.coordinationfunction.Hcf;

// Applies the DCC off-time before EDCA contention and at a channel grant.
// Stock HCF does not expose a complete exchange for airtime reservation.
module ItsG5Hcf extends Hcf
{
    parameters:
        string dataAdmissionModule = default("");
        @class(ItsG5Hcf);
        @display("i=rodas/itsg5_mac");
}
