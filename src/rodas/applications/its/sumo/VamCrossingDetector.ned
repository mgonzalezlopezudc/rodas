//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.applications.its.sumo;

import inet.common.SimpleModule;

// One car, one equipped rider and a mapped crossing. At each VAM reception,
// compare the car's remaining lane travel time with a straight-line prediction
// from the rider's last reported position, heading and speed. Scene coordinates
// must be east/north in metres. The conflict point defaults to the scene origin.
simple VamCrossingDetector extends SimpleModule
{
    parameters:
        double decisionTime @unit(s) = default(-1s); // Optional one-shot evaluation of the latest received cyclist.
        @signal[decisionAge](type=simtime_t);
        @statistic[decisionAge](record=vector; unit=s);
        bool useCpm = default(false);
        string vamModule = default("^.vam");
        string mobilityModule = default("^.mobility");
        string positionModule = default("^.position");
        int riderId;
        string turningLane;
        double turningCrossing @unit(m);
        double conflictX @unit(m) = default(0m); // East coordinate of the crossing in the scene.
        double conflictY @unit(m) = default(0m); // North coordinate of the crossing in the scene.
        double horizon @unit(s);
        double maxSeparation @unit(s);
        double maxReportAge @unit(s) = default(250ms);
        double maxLateralDistance @unit(m) = default(2m);
        @class(VamCrossingDetector);
        @display("i=rodas/its_perception");
        @signal[crossingRisk](type=long);
        @signal[staleReport](type=long);
        @signal[turningEta](type=double);
        @signal[throughEta](type=double);
        @statistic[crossingRisk](record=count,vector);
        @statistic[staleReport](record=count,vector);
        @statistic[turningEta](record=vector; unit=s);
        @statistic[throughEta](record=vector; unit=s);
}
