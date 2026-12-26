// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.its;
import inet.common.SimpleModule;

// Two-movement corridor experiment. Both sides use simulation time as
// milliseconds since the start of the same year.
simple SignalPriorityService extends SimpleModule
{
    parameters:
        int stationId;
        string light = default("");
        int intersection = default(0);
        string managerModule = default("^.^.sumoManager");
        double minimumGreen @unit(s) = default(1s);
        double requestAt @unit(s) = default(400ms);
        double arrival @unit(s) = default(4s);
        double cancelAt @unit(s) = default(-1s);
        double updateAt @unit(s) = default(-1s);
        bool suppressFinal = default(false);
        bool enabled = default(true);
        @class(SignalPriorityService);
        @signal[requestReceived](type=long);
        @statistic[requestReceived](record=count,vector);
        @signal[submitted](type=inet::Packet);
        @signal[decision](type=long);
        @signal[responseDelay](type=simtime_t);
        @signal[observedPhase](type=long);
        @statistic[submitted](record=count,vector(packetBytes));
        @statistic[decision](record=count,vector);
        @statistic[responseDelay](record=count,vector; unit=s);
        @statistic[observedPhase](record=vector);
    gates:
        input lowerLayerIn;
        output lowerLayerOut;
}
