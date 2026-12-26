// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.its;
import inet.common.SimpleModule;

// Fixed lidar on a Salzburg crossing. With no SUMO manager this is a receiver.
simple CpmService extends SimpleModule
{
    parameters:
        int stationId;
        string managerModule = default("");
        string positionModule = default("^.position");
        string rider = default("rider");
        string car = default("car");
        double riderLength @unit(m) = default(1.95m);
        double carLength @unit(m) = default(4.76m);
        bool sensorOnly = default(false);
        @signal[observation](type=object);
        bool obstructed = default(false);
        double radius @unit(m) = default(40m);
        int timestampLagMs = default(0); // Measurement timestamp bias for the age experiment.
        double delay @unit(s) = default(0s);
        double interval @unit(s) = default(100ms);
        volatile double eastError @unit(m) = default(0m);
        volatile double northError @unit(m) = default(0m);
        int budget @unit(B) = default(1394B);
        @class(CpmService);
        @signal[assembled](type=long);
        @statistic[assembled](record=count,vector);
        @signal[reportSubmitted](type=inet::Packet);
        @signal[reportReceived](type=inet::Packet);
        @signal[objectAge](type=simtime_t);
        @statistic[reportSubmitted](record=count,vector(packetBytes));
        @statistic[reportReceived](record=count,vector(packetBytes));
        @statistic[objectAge](record=count,vector; unit=s);
    gates:
        input lowerLayerIn;
        output lowerLayerOut;
}
