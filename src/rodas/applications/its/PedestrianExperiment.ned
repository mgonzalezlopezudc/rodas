// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.its;
import inet.common.SimpleModule;

moduleinterface ICrossingPerception
{
    parameters:
        int stationId;
        bool useCpm;
    gates:
        input lowerLayerIn;
        output lowerLayerOut;
}

// Unsigned sensor experiment with a private control and a one-pedestrian CPM option.
simple PedestrianExperiment extends SimpleModule like ICrossingPerception
{
    parameters:
        int stationId;
        bool sensorEnabled = default(true);
        volatile bool sensorBlocked = default(false); // Suppress observations, including a startup control.
        bool transmit = default(false);
        double transmissionDelay @unit(s) = default(1ms); // Processing delay after sampling.
        double sampleInterval @unit(s) = default(100ms); // Minimum time between sensor attempts.
        double sampleStart @unit(s) = default(100ms); // Earliest sample on either SUMO step grid.
        bool receiver = default(false);
        bool acceptRadio = default(true);
        bool fusion = default(false);
        string managerModule = default("^.^.sumoManager");
        string mobilityModule = default("^.mobility");
        string pedestrianId = default("walker"); // Read only by the sensor.
        string occluderId = default("van"); // Read only by the sensor.
        bool occlusion = default(true);
        double occluderRadius @unit(m) = default(3m);
        double range @unit(m) = default(70m);
        double maxAge @unit(s) = default(500ms);
        double conflictX @unit(m) = default(54.8m);
        double conflictY @unit(m) = default(58.4m);
        double maxLateral @unit(m) = default(2m);
        double horizon @unit(s) = default(5s);
        double separation @unit(s) = default(2s);
        bool useCpm = default(false);
        string positionModule = default("^.position");
        int port = default(useCpm ? 2009 : 60004);
        @class(PedestrianExperiment);
        @signal[observed](type=long);
        @signal[submitted](type=long);
        @signal[received](type=long);
        @signal[used](type=long);
        @signal[usableSources](type=long);
        @signal[risk](type=long);
        @signal[brake](type=long);
        @signal[speed](type=double);
        @statistic[observed](record=count,vector);
        @statistic[submitted](record=count,vector);
        @statistic[received](record=count,vector);
        @statistic[used](record=count,vector);
        @statistic[usableSources](record=vector);
        @statistic[risk](record=count,vector);
        @statistic[brake](record=count,vector);
        @statistic[speed](record=vector; unit=mps);
    gates:
        input lowerLayerIn;
        output lowerLayerOut;
}
