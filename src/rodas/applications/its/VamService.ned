//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.applications.its;

import inet.common.SimpleModule;

// Periodic individual VRU Awareness Messages (ETSI TS 103 300-3 V2.4.1).
// Bind BTP-B port 2018 for single-hop reports. The caller chooses a fixed
// interval for timing experiments. This service does not manage clusters or
// implement adaptive generation. The codec supports all VAM containers.
// reportReceived carries VamReport details with the decoded PDU and fix time.
simple VamService extends SimpleModule
{
    parameters:
        int stationId;
        int stationType; // For senders, use 1 (pedestrian), 2 (cyclist), 12 (light VRU vehicle) or 13 (animal).
        bool generationEnabled = default(false);
        double startDelay @unit(s) = default(100ms);
        double interval @unit(s) = default(500ms);
        double lowFrequencyInterval @unit(s) = default(2s); // Minimum elapsed time before including the profile again.
        string positionModule = default("^.position");
        @class(VamService);
        @display("i=rodas/its_perception");
        @signal[reportSubmitted](type=inet::Packet);
        @signal[reportReceived](type=inet::Packet);
        @signal[reportAge](type=simtime_t);
        @signal[reportedObjects](type=long);
        @signal[objectId](type=long);
        @signal[objectX](type=double);
        @signal[objectY](type=double);
        @signal[objectSpeed](type=double);
        @statistic[reportSubmitted](record=count,vector(packetBytes));
        @statistic[reportReceived](record=count,vector(packetBytes));
        @statistic[reportAge](record=vector,max; unit=s);
        @statistic[reportedObjects](record=vector,sum,max);
        @statistic[objectId](record=vector);
        @statistic[objectX](record=vector,min,max; unit=m);
        @statistic[objectY](record=vector,min,max; unit=m);
        @statistic[objectSpeed](record=vector,min,max; unit=mps);
    gates:
        input lowerLayerIn;
        output lowerLayerOut;
}
