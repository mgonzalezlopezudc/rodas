//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#include "rodas/linklayer/ieee80211/mgmt/Ieee80211MgmtOcb.h"

namespace inet::ieee80211 {

Define_Module(Ieee80211MgmtOcb);

void Ieee80211MgmtOcb::initialize(int stage)
{
    Ieee80211MgmtBase::initialize(stage);
    if (stage == INITSTAGE_LOCAL) {
        // Stock INET uses the independent data path for direct station delivery.
        mib->mode = Ieee80211Mib::INDEPENDENT;
        mib->bssData.bssid = MacAddress::BROADCAST_ADDRESS;
    }
}

} // namespace inet::ieee80211
