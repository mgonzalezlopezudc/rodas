//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.linklayer.ieee80211.mgmt;
import inet.linklayer.ieee80211.mgmt.Ieee80211MgmtAdhoc;

//
// Allows direct data exchange on a common channel without scanning for an
// access point or associating with one.
//
// The extended INET build selects operation outside a basic service set (OCB)
// at initialization. Stock INET 4.8 uses its independent data path with a
// wildcard BSSID, so frame filtering can differ from native OCB. The model
// omits optional OCB management services.
//
// @see ~Ieee80211MgmtAdhoc, ~ItsG5Interface
//
simple Ieee80211MgmtOcb extends Ieee80211MgmtAdhoc
{
    parameters:
        @class(Ieee80211MgmtOcb);
        @display("i=rodas/itsg5_mac");
}
