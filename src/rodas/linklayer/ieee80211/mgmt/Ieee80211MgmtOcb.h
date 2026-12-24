//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#ifndef __INET_IEEE80211MGMT_OCB_H
#define __INET_IEEE80211MGMT_OCB_H

#include "inet/linklayer/ieee80211/mgmt/Ieee80211MgmtAdhoc.h"

namespace inet::ieee80211 {

/**
 * IEEE 802.11 management module for Outside the Context of a BSS (OCB) operation.
 *
 * Selects OCB when the framework supports it. Stock INET uses independent
 * operation with a wildcard BSSID for direct delivery without association.
 */
class INET_API Ieee80211MgmtOcb : public Ieee80211MgmtAdhoc
{
  protected:
    /**
     * Sets the station mode in the local initialization stage.
     *
     * @param stage Current initialization stage.
     */
    virtual void initialize(int stage) override;
};

} // namespace inet::ieee80211

#endif
