// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.physicallayer.wired.ethernet;

import inet.common.SimpleModule;

// Observe a 10BASE-T1S PLCA control function without changing its channel access.
simple PlcaStatus extends SimpleModule
{
    parameters:
        string controlModule;
        bool watchReceivedBeacons = default(false); // For non-coordinators, expire from the last received BEACON
        bool enabled = default(true); // Monitor enable, independent of the INET PHY.
        double holdTime @unit(s) = default(13009us); // 130090 bit times at 10 Mb/s
        @class(::inet::PlcaStatus);
        @signal[plcaStatus](type=bool);
        @statistic[plcaStatus](source=plcaStatus; record=vector; interpolationmode=sample-hold);
}
