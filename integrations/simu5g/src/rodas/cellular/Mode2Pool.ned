// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.cellular;

import inet.common.SimpleModule;

// Slot-level experimental NR PC5 Mode 2 bearer for three DENM stations.
simple Mode2Pool extends SimpleModule
{
    parameters:
        @class(Mode2Pool);
        string source = default("^.front.denm");
        string competitor = default("^.middle.denm");
        string destination = default("^.rear.denm");
        string sourceMobility = default("^.front.mobility");
        string competitorMobility = default("^.middle.mobility");
        string destinationMobility = default("^.rear.mobility");

        int numerology = default(0); // 0, 1 or 2. Slot offsets use the selected clock.
        // Scripted acquisition on one carrier. Switch maps between slot transactions.
        // "acquiring" keeps the last applied pool until the new source is selected.
        string poolSource @mutable = default("preconfigured");
        // "network" accepts decoded scan and segment events after startup.
        string networkObservation @mutable = default("");
        string poolBitmap = default("11101");
        string commonPoolBitmap = default("");
        string dedicatedPoolBitmap = default("");
        string unavailableSlots = default(""); // S-SSB and non-SL slot indices in a 10,240 ms cycle.
        int subchannels = default(2);
        string rrcPoolUper = default(""); // Restricted SL-ResourcePool-r16 UPER overrides subchannels.
        int selectionStartSlots = default(2);
        int selectionEndSlots = default(12);
        // Zero filters by completion before sensing. Values 1, 5, 10 and 20
        // scale by 2^numerology and apply the minimum to the inclusive radio window first.
        int selectionWindowMinSlots = default(0);
        double sensingWindow @unit(s) = default(100ms);
        int sensingProcessingSlots = default(numerology == 2 ? 2 : 1);
        double reservationPeriod @unit(s) = default(100ms);
        double competitorReservationPeriod @unit(s) = default(0s); // Zero inherits reservationPeriod.
        int lateCheckSlots = default(0); // Zero disables the additional check before first transmission.
        bool preemptionEnabled = default(false); // Check previously advertised resources for higher priorities.
        double packetDelayBudget @unit(s) = default(50ms);
        int retainedPercent = default(20);
        int sourcePriority = default(3);
        int competitorPriority = default(3);
        int destinationPriority = default(3);
        // Parallel peer decisions. At or beyond the packet deadline the pending request expires.
        double serviceResponseDelay @unit(s) = default(0s);
        bool serializedPc5 = default(false); // Fixed test profile: local IDs and security disabled.
        bool serviceResponseLoss = default(false); // Suppress all responses until the packet deadline.
        // Zero disables submissions. Accepted-service lists control reception.
        // Empty accepted-service lists retain the station's single service.
        string sourceAcceptedServices = default("");
        string competitorAcceptedServices = default("");
        string destinationAcceptedServices = default("");
        // One local QoS flow (PFI 1); zero accepts any requested PQI.
        int sourcePqi = default(1);
        int competitorPqi = default(1);
        int destinationPqi = default(1);
        int sourceAcceptedPqi = default(0);
        int competitorAcceptedPqi = default(0);
        int destinationAcceptedPqi = default(0);
        int sourceService = default(1);
        int competitorService = default(1);
        int destinationService = default(1);
        string rsrpThresholds = default(""); // 64 dBm values in receive-priority-first order, or the default table.
        double rsrpThresholdDbm = default(-90);
        int sourcePreference = default(-1); // -1 draws uniformly from the reported candidates.
        int competitorPreference = default(-1);
        int destinationPreference = default(-1);
        int reselectionCounter = default(0); // 0 draws from the profile's MAC counter interval.
        double keepProbability = default(0);

        double frequency @unit(Hz) = default(5.9GHz);
        double transmitPowerDbm = default(20);
        double noisePowerDbm = default(-105);
        double controlSinrDb = default(-4);
        double secondStageSinrDb = default(-4);
        double dataSinrDb = default(2);
        bool hiddenCompetitor = default(false);
        double hiddenAttenuationDb = default(80); // Additional loss in both directions between source and competitor.
        int transportBlockBytes = default(96);
        int bearerOverheadBytes = default(8);
        // Bounded 10-PRB, one-subchannel profile; legacy fixed block remains the default.
        bool resourceCapacityEnabled = default(false);
        int dataMcs = default(5); // MCS table 1 index, 0 to 28.
        bool mcsDecoderEnabled = default(false);
        double mcsDecoderMarginDb = default(4); // Shannon threshold margin, an experiment parameter.


        bool feedbackEnabled = default(false); // Source and competitor unicast to destination, destination to source.
        int feedbackPeriodSlots = default(2); // Logical pool slots, 1, 2 or 4.
        int feedbackMinGapSlots = default(2); // Logical pool slots.
        double feedbackSinrDb = default(-4);
        int maxRetransmissions = default(1);

        @signal[attempts](type=long);
        @signal[transmissionSlot](type=long);
        @signal[controlDecoded](type=long);
        @signal[secondStageDecoded](type=long);
        @signal[dataDecoded](type=long);
        @signal[delivered](type=long);
        @signal[retransmissions](type=long);
        @signal[dropped](type=long);
        @signal[feedback](type=long);
        @signal[overlap](type=long);
        @signal[sinr](type=double);
        @statistic[attempts](record=count,vector);
        @statistic[transmissionSlot](record=count,vector);
        @statistic[controlDecoded](record=count,sum,vector);
        @statistic[secondStageDecoded](record=count,sum,vector);
        @statistic[dataDecoded](record=count,sum,vector);
        @statistic[delivered](record=count,vector);
        @statistic[retransmissions](record=count,vector);
        @statistic[dropped](record=count,vector);
        @statistic[feedback](record=count,vector);
        @statistic[overlap](record=count,sum,vector);
        @statistic[sinr](record=vector);

    gates:
        input in @directIn;
}
