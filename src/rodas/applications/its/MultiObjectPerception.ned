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
        string policyMode @enum("legacy","fixed","predictive","occupancy","kalman","swept") = default("legacy");
        double vehicleLength @unit(m) = default(4.5m);
        double vehicleWidth @unit(m) = default(1.8m);
        double objectRadius @unit(m) = default(0.3m);
        double predictionSigma = default(0); // Scale the projected standard deviation in the initial overlap test.
        double reactionTime @unit(s) = default(200ms);
        double brakingLimit @unit(mps2) = default(4.5mps2);
        double friction = default(1);
        double rampJerk = default(0); // m/s³, zero for step braking.
        string reportPriority @enum("none","risk","deadline") = default("none");
        string targetVehicle = default("car"); // Idealized shared ego state for the scheduling experiment.
        double reportDeadline @unit(s) = default(1s);
        double holdTime @unit(s) = default(2s); // Maximum duration after the last usable observation.
        double clearTime @unit(s) = default(200ms); // Clearance must persist before withdrawal.
        double processNoise = default(0.5); // Square root of continuous acceleration-noise intensity, m/s^1.5.
        double measurementSigma @unit(m) = default(0.5m);
        double gateSigma = default(3);
        double localReliability = default(1); // Relative precision of the car sensor, in (0,1].
        double remoteReliability = default(1); // Relative precision of remote reports, in (0,1].
        @signal[policyState](type=long); // 0 clear, 1 observed, 2 degraded
        @signal[predictedX](type=double);
        @signal[predictedY](type=double);
        @signal[predictedSigma](type=double);
        @statistic[policyState](record=vector);
        @statistic[predictedX](record=vector);
        @statistic[predictedY](record=vector);
        @statistic[predictedSigma](record=vector);
        bool observeCycles = default(false); // SUMO vehicles with the cyclist prefix
        bool adaptiveCpm = default(false);
        double busyThreshold = default(0.1); // Sender's most recent local busy fraction
        bool newestWaitingFirst = default(false); // Never preempt the in-service envelope
        double receptionLoss = default(0); // Independent loss after delivery, before verification
        @signal[receptionLost](type=long);
        @statistic[receptionLost](record=vector,count);
        @signal[adaptiveInterval](type=long);
        @statistic[adaptiveInterval](record=vector,count);
        @signal[verified](type=long);
        @statistic[verified](record=vector,count);
        @signal[verificationDropped](type=long);
        @statistic[verificationDropped](record=vector,count);
        @class(MultiObjectPerception);
    gates:
        input sidelinkIn @directIn;
        input replay @directIn;
}
