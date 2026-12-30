// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.automotive.management;

import rodas.applications.canapp.CanApp;

// Bounded NM state-machine experiment. Controller sleep is configured independently.
simple CanNmDemo extends CanApp
{
    parameters:
        bool distributedReady = default(false); // Periodic local readiness and peer gate on one CAN channel.
        string shutdownPartner = default(""); // Optional reciprocal CanNmDemo on a second bus.
        int coordinatorPeerMask = default(0); // Bit n selects CAN NM identifier nmBase+n.
        int coordinatorPeerNmId = default(-1); // Required peer CAN identifier when gating sleep.
        bool waitForCoordinatorReady = default(false); // Gate ready-sleep timeout on one peer indication.
        double coordinatorSetAt @unit(s) = default(-1s);
        double coordinatorClearAt @unit(s) = default(-1s);
        @signal[nmCoordinatorReady](type=long);
        @statistic[nmCoordinatorReady](record=vector);
        bool trackTxConfirmation = default(false); // Observe the CAN MAC confirmation by packet tree ID.
        double txConfirmationTimeout @unit(s) = default(10ms);
        @signal[nmTxConfirmed](type=long);
        @signal[nmTxTimeout](type=long);
        @statistic[nmTxConfirmed](record=count,vector);
        @statistic[nmTxTimeout](record=count,vector);
        int nmNodeId = default(-1); // 0..255 enables the eight-byte NM profile
        double pnClusterTimeout @unit(s) = default(0s); // Opt-in expiry of received partial-network requests.
        @signal[nmActiveClusters](type=long);
        @statistic[nmActiveClusters](record=vector);
        int nmClusters = default(0); // Local partial network mask, zero disables filtering
        bool nodeDetection = default(false);
        double repeatRequestAt @unit(s) = default(-1s);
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
        string startupPolicy @enum("immediate","queue","reject") = default("immediate");
        string managedController = default(""); // Optional local CAN MAC to wake on active startup and sleep on BUS_SLEEP.
        int servicePeerNmId = default(0x601); // Peer NM frame indicates application startup.
        @signal[serviceCommand](type=long);
        @signal[serviceRejected](type=long);
        @signal[serviceConfirmation](type=long);
        @statistic[serviceCommand](record=count,vector);
        @statistic[serviceRejected](record=count,vector);
        @statistic[serviceConfirmation](record=count,vector);
        @signal[unlockDelay](type=simtime_t);
        @statistic[unlockDelay](unit=s; record=count,vector; interpolationmode=none);
        @signal[nmState](type=long);
        @signal[nmWakeIndication](type=long);
        @statistic[nmState](record=vector; interpolationmode=sample-hold);
        @statistic[nmWakeIndication](record=count,vector; interpolationmode=none);
}
