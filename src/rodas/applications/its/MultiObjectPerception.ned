// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.its;

// Opt-in crossing comparison. The fixed path delivers the same encoded
// bytes as the radio path, with deterministic faults on segment two.
simple MultiObjectPerception extends PedestrianExperiment
{
    parameters:
        string association @enum("separate","freshest","average") = default("average");
        double matchDistance @unit(m) = default(3m);
        double matchSpeed @unit(mps) = default(2mps);
        double fieldOfView @unit(deg) = default(360deg);
        double positionStddev @unit(m) = default(0m);
        double missProbability = default(0);
        bool scriptedTargets = default(false); // Add a cyclist and a parked car
        bool applyBrake = default(true);
        bool reverseList = default(false); // Wire order control for one unsegmented report
        int budget @unit(B) = default(1394B);
        bool fixedDelivery = default(false);
        string fixedReceiver = default("^.^.car.perception");
        double deliveryDelay @unit(s) = default(1ms);
        double secondDelay @unit(s) = default(deliveryDelay);
        bool dropSecond = default(false);
        bool duplicateSecond = default(false);
        bool reverseDelivery = default(false); // Stagger earlier segments by an extra millisecond per position
        double sensorStop @unit(s) = default(9s);
        bool continuous = default(false); // Publish renewable risk levels to an external controller.
        double approachAcceleration @unit(mps2) = default(0mps2);
        double approachLimit @unit(mps) = default(10mps);
        double refreshInterval @unit(s) = default(200ms);
        double clearanceMargin @unit(m) = default(1.5m); // Keep a detected conflict active until the walker clears the lane.
        double uncertainty @unit(m) = default(0m); // Extra projected travel distance allowed in arrival-time matching.
        bool requireAgreement = default(false); // At least two unambiguous reporters for a new intervention.
        double northBias @unit(m) = default(0m); // Reference fix error at t=0
        double northDrift @unit(mps) = default(0mps);
        volatile bool fixAvailable = default(true);
        bool periodicObjects = default(false); // Report all currently detected objects at each sample.
        string sidelinkModule = default("");
        string trustRoot = default(""); // Empty selects the unsigned profile
        string credential = default("");
        bool corruptSignature = default(false);
        double verificationTime @unit(s) = default(1ms);
        int verificationCapacity = default(8); // Includes the packet in service.
        @signal[verified](type=long);
        @statistic[verified](record=vector,count);
        @signal[verificationDropped](type=long);
        @statistic[verificationDropped](record=vector,count);
        @class(MultiObjectPerception);
    gates:
        input sidelinkIn @directIn;
        input replay @directIn;
}
