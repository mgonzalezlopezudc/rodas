// SPDX-License-Identifier: LGPL-3.0-or-later

package rodas.physicallayer.wireless.ieee80211;

import inet.physicallayer.wireless.common.analogmodel.scalar.ScalarTransmitterAnalogModel;

//
// Gives every ITS-G5 transmission a bandwidth of 10 MHz in the scalar
// radio model. Stock INET 4.8 can report 20 MHz for an OFDM mode with
// 10 MHz spacing. This module keeps the simulated signal on the channel
// width used by ~ItsG5Interface.
//
module ItsG5ScalarTransmitterAnalogModel extends ScalarTransmitterAnalogModel
{
    parameters:
        @class(ItsG5ScalarTransmitterAnalogModel);
        @display("i=rodas/itsg5_mac");
}
