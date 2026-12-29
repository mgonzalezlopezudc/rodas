// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.cellular;

import inet.applications.contract.IApp;
import inet.node.ethernet.Eth10G;
import rodas.cellularexamples.braking.CellularBraking;
import simu5g.nodes.MecHost;

network DrivingNetwork extends CellularBraking
{
    submodules:
        mecHostEast: MecHost {
            @display("p=950,210");
        }
    connections:
        mecHostEast.ppp++ <--> Eth10G <--> iUpf.pppg++;
}

// Self reports and optional line-of-sight observations of one known object.
simple DrivingClient like IApp
{
    parameters:
        @class(DrivingClient);
        string mobilityModule;
        string observedModule = default("");
        string directory = default("^.^.mecHost.independentMecApp[0]");
        int port = default(5200);
        bool enabled = default(true);
        double interval @unit(s) = default(100ms);
        double silenceStart @unit(s) = default(0s);
        double silenceEnd @unit(s) = default(0s);
        double sensorRange @unit(m) = default(120m);
        double obstacleX @unit(m) = default(44m);
        double obstacleY @unit(m) = default(79m);
        double obstacleRadius @unit(m) = default(12m);
        double observationBiasX @unit(m) = default(0m);
        @signal[reportSent](type=long);
        @signal[occluded](type=long);
        @signal[commandRejected](type=long);
        @signal[controlMode](type=long);
        @signal[controlReleased](type=long);
        @signal[speedCommand](type=double);
        @statistic[reportSent](record=vector);
        @statistic[occluded](record=vector);
        @statistic[commandRejected](record=vector);
        @statistic[controlMode](record=vector);
        @statistic[controlReleased](record=vector);
        @statistic[speedCommand](record=vector);
    gates:
        input socketIn;
        output socketOut;
}

// The west host also maintains the service directory. Only the active host
// holds the driving session. A direct control channel carries the checkpoint.
simple DrivingMec like IApp
{
    parameters:
        @class(DrivingMec);
        string functionName @enum("platoon","fusion","crossing","merge");
        int port = default(5200);
        bool standby = default(false);
        string nextSite = default("");
        double boundaryX @unit(m) = default(135m);
        bool keepState = default(true);
        double migrationDelay @unit(s) = default(150ms);
        double maxAge @unit(s) = default(400ms);
        double serviceTime @unit(s) = default(2ms);
        int capacity = default(6);
        bool useLeader = default(true);
        double headway @unit(s) = default(2.666666667s);
        double standstillSpacing @unit(m) = default(10m);
        double correctionTime @unit(s) = default(2s);
        double predictionTime @unit(s) = default(0.35s);
        double horizon @unit(s) = default(5s);
        double missDistance @unit(m) = default(8m);
        double conflictX @unit(m) = default(100m);
        double conflictY @unit(m) = default(100m);
        double separation @unit(s) = default(2.5s);
        double clearance @unit(m) = default(8m);
        @signal[serviceStarted](type=long);
        @signal[migrationStarted](type=long);
        @signal[restoredTracks](type=long);
        @signal[serviceDrop](type=long);
        @signal[processedSource](type=long);
        @signal[observerCount](type=long);
        @signal[fusedX](type=double);
        @signal[reservation](type=long);
        @signal[spacingError](type=double);
        @statistic[serviceStarted](record=vector);
        @statistic[migrationStarted](record=vector);
        @statistic[restoredTracks](record=vector);
        @statistic[serviceDrop](record=vector);
        @statistic[processedSource](record=vector);
        @statistic[observerCount](record=vector);
        @statistic[fusedX](record=vector);
        @statistic[reservation](record=vector);
        @statistic[spacingError](record=vector);
    gates:
        input socketIn;
        output socketOut;
        input checkpoint @directIn;
}
