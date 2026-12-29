// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.cellular;
import inet.applications.contract.IApp;

// A source samples either its own SUMO mobility or an ideal, range-limited
// third-party observation. A receiver controls only its own SUMO mobility.
simple CooperationClient like IApp
{
    parameters:
        @class(CooperationClient);
        string mobilityModule;
        string observedModule = default("");
        bool sendReports = default(false);
        bool perception = default(false);
        string destAddress = default("mecHost.virtualisationInfrastructure");
        int reportDestination = default(1);
        int localPort = default(5100);
        int destPort = default(5100);
        double interval @unit(s) = default(100ms);
        double maxAge @unit(s) = default(500ms);
        double sensorRange @unit(m) = default(120m);
        double horizon @unit(s) = default(5s);
        double missDistance @unit(m) = default(8m);
        double standstillGap @unit(m) = default(10m);
        double headway @unit(s) = default(1.5s);
        double gain = default(0.5);
        @signal[reportSent](type=long);
        @signal[reportReceived](type=long);
        @signal[reportDropped](type=long);
        @signal[risk](type=long);
        @signal[speedCommand](type=double);
        @signal[controlReleased](type=long);
        @statistic[reportSent](record=count,vector);
        @statistic[reportReceived](record=count,vector);
        @statistic[reportDropped](record=count,vector);
        @statistic[risk](record=vector);
        @statistic[speedCommand](record=vector);
        @statistic[controlReleased](record=count,vector);
    gates:
        input socketIn;
        output socketOut;
}

// Bounded pending reports; expiry is checked before and after the delay.
simple CooperationMec like IApp
{
    parameters:
        @class(CooperationMec);
        int localPort = default(5100);
        int destPort = default(5100);
        int capacity = default(4);
        double processingDelay @unit(s) = default(1ms);
        double maxAge @unit(s) = default(500ms);
        @signal[reportQueued](type=long);
        @signal[reportRelayed](type=long);
        @signal[queueDropped](type=long);
        @signal[queueWait](type=double);
        @statistic[reportQueued](record=count,vector);
        @statistic[reportRelayed](record=count,vector);
        @statistic[queueDropped](record=count,vector);
        @statistic[queueWait](record=vector);
    gates:
        input socketIn;
        output socketOut;
}
