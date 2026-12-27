// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.automotive.management;

import rodas.applications.canapp.CanApp;

// Bounded NM state-machine experiment. The CAN controller remains physically awake.
simple CanNmDemo extends CanApp
{
    parameters:
        @class(::inet::can::CanNmDemo);
        int nmBase = default(0x600);
        double requestAt @unit(s) = default(-1s);
        double releaseAt @unit(s) = default(-1s);
        double secondRequestAt @unit(s) = default(-1s);
        double repeatTime @unit(s) = default(20ms);
        double cycleTime @unit(s) = default(5ms);
        double nmTimeout @unit(s) = default(15ms);
        double waitSleepTime @unit(s) = default(10ms);
        bool passiveStartup = default(true);
        bool alwaysActive = default(false);
        string serviceRole @enum("none","body","lock") = default("none");
        double serviceDelay @unit(s) = default(3ms);
        @signal[unlockDelay](type=simtime_t);
        @statistic[unlockDelay](unit=s; record=count,vector; interpolationmode=none);
        @signal[nmState](type=long);
        @signal[nmWakeIndication](type=long);
        @statistic[nmState](record=vector; interpolationmode=sample-hold);
        @statistic[nmWakeIndication](record=count,vector; interpolationmode=none);
}
