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
        @class(MultiObjectPerception);
    gates:
        input replay @directIn;
}
