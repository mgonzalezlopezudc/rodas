// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.its.sumo;
import inet.common.SimpleModule;
// Fixed recognition and entry points in a straight eastbound scene.
simple PhysicalRoadSign extends SimpleModule
{
    parameters:
        string mobilityModule = default("^.mobility");
        string managerModule = default("^.^.sumoManager");
        double recognitionX @unit(m) = default(30m);
        double entryX @unit(m) = default(35m);
        double exitX @unit(m) = default(150m);
        double limit @unit(mps) = default(4mps);
        @class(PhysicalRoadSign);
        @signal[recognized](type=double);
        @signal[entrySpeed](type=double);
        @signal[withdrawn](type=long);
        @statistic[recognized](record=vector; unit=mps);
        @statistic[entrySpeed](record=vector; unit=mps);
        @statistic[withdrawn](record=vector);
}
