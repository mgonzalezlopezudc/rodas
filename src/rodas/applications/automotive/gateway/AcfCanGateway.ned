// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.automotive.gateway;

import inet.common.SimpleModule;

// One native Ethernet peer and one local CAN interface. Each direction has
// one stream. Duplex endpoints require disjoint local and remote CAN IDs.
simple AcfCanGateway extends SimpleModule
{
    parameters:
        string interfaceTableModule;
        string direction @enum(talker,listener,duplex);
        int busId = default(1); // ACF bus number for the mapped pair
        int transmitStream = default(1);
        int receiveStream = default(1);
        int transmitId = default(-1); // -1 admits all local data frame IDs
        int receiveId = default(-1); // -1 admits all remote data frame IDs
        int initialSequence = default(0);
        int maxPayload @unit(B) = default(1500B); // Includes the TSCF header
        double maxWait @unit(s) = default(0s); // Oldest record's maximum wait
        int urgentId = default(-1); // Optional shorter budget on this CAN ID
        double urgentWait @unit(s) = default(0s);
        // Per-route remaining time at CAN ingress, including downstream service.
        // Entries have the form {id: 0x100, budget: 1ms, reserve: 250us}.
        object ingressBudgets = default([]);
        double presentationDelay @unit(s) = default(0s); // Relative to batch closure
        int presentationCapacity = default(64); // Batches awaiting presentation
        @class(::inet::automotive::AcfCanGateway);
        @lifecycleSupport;
        @signal[batchSize](type=long);
        @signal[batchSequence](type=long);
        @signal[batchReceived](type=long);
        @signal[sequenceGap](type=long);
        @signal[batchOverflow](type=long);
        @signal[recordRejected](type=long);
        @signal[batchRejected](type=long);
        @signal[recordDiscarded](type=long);
        @signal[canSubmitted](type=long);
        @signal[oldestWait](type=simtime_t);
        @signal[presentationWait](type=simtime_t);
        @statistic[batchSize](record=count,vector,sum);
        @statistic[batchSequence](record=vector);
        @statistic[batchReceived](record=count,vector);
        @statistic[sequenceGap](record=count,vector);
        @statistic[batchOverflow](record=count);
        @statistic[recordRejected](record=count);
        @statistic[batchRejected](record=count);
        @statistic[recordDiscarded](record=sum);
        @statistic[canSubmitted](record=count,vector);
        @statistic[oldestWait](record=vector,max; unit=s);
        @statistic[presentationWait](record=vector,max; unit=s);
    gates:
        input canIn;
        output canOut;
        input ethernetIn;
        output ethernetOut;
}
