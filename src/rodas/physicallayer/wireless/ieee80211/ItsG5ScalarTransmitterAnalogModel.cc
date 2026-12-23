// SPDX-License-Identifier: LGPL-3.0-or-later

#include "inet/physicallayer/wireless/common/analogmodel/scalar/ScalarTransmitterAnalogModel.h"

namespace inet::physicallayer {

class ItsG5ScalarTransmitterAnalogModel : public ScalarTransmitterAnalogModel
{
  protected:
    // INET 4.8 OFDM modes with 10 MHz spacing report 20 MHz bandwidth.
    // The ITS-G5 interface uses a fixed 10 MHz channel for every PPDU.
    virtual Hz computeBandwidth(Hz) const override { return MHz(10); }
};

Define_Module(ItsG5ScalarTransmitterAnalogModel);

} // namespace inet::physicallayer
