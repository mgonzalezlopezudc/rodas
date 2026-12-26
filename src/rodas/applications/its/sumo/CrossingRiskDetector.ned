//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.applications.its.sumo;

import inet.common.SimpleModule;

//
// Ideal roadside observation of a single pair on known, intersecting SUMO lanes.
// Each step estimates when the two front bumpers will reach the crossing at
// their current speeds. When both are within the horizon and the arrival times
// differ by at most maxSeparation, raise one alarm for this encounter. Enable
// observeVehicleLanes on the manager. The two distances are measured along
// their respective lanes from the lane start, not from the detector.
//
// @see ~DenmService, ~SumoScenarioManager
//
simple CrossingRiskDetector extends SimpleModule
{
    parameters:
        string sensorModule = default(""); // Optional local CPM sensor. SUMO lane observations then supply evaluation traces only.
        xml lanes = default(xml("<net/>"));
        string managerModule = default("^.sumoManager");
        string denmModule = default("^.roadside.denm");
        string turningVehicle;
        string throughVehicle;
        string turningLane;
        string throughLane;
        double turningCrossing @unit(m);
        double throughCrossing @unit(m);
        double latitude @unit(deg);
        double longitude @unit(deg);
        double horizon @unit(s);
        double maxSeparation @unit(s);
        int validity @unit(s);
        int radius @unit(m);
        bool broadcast = default(true);
        bool monitorOnly = default(false); // Record motion for comparison without performing roadside detection.
        @class(CrossingRiskDetector);
        @display("i=rodas/its_denm");
        @signal[turningDistance](type=double);
        @signal[throughDistance](type=double);
        @signal[turningSpeed](type=double);
        @signal[throughSpeed](type=double);
        @signal[riskDetected](type=long);
        @statistic[turningDistance](record=vector; unit=m);
        @statistic[throughDistance](record=vector; unit=m);
        @statistic[turningSpeed](record=vector; unit=mps);
        @statistic[throughSpeed](record=vector; unit=mps);
        @statistic[riskDetected](record=count,vector);
}
