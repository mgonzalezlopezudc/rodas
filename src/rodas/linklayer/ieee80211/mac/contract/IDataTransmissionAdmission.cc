//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#include "rodas/linklayer/ieee80211/mac/contract/IDataTransmissionAdmission.h"

namespace inet::ieee80211 {

simsignal_t dataTransmissionAdmissionChangedSignal = cComponent::registerSignal("admissionChanged");

} // namespace inet::ieee80211
