// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.someip;
import inet.common.SimpleModule;
import inet.applications.contract.IApp;

simple WheelSpeed extends SimpleModule like IApp
{
    parameters:
        @class(WheelSpeed);
        @lifecycleSupport;
        bool provider = default(false);
        string peer = default("server");
        string transport = default("udp") @enum(udp,tp,tcp);
        // The protected telemetry message exceeds one UDP payload. A provider
        // without segmentation permission drops it before sending any pieces.
        bool tpSegmentationEnabled = default(true);
        // Receiver policy for protected telemetry, including the E2E header.
        int tpMaxPayloadBytes = default(65528);
        // Log restored SOME/IP bytes before application and E2E validation.
        bool traceTpHandoff = default(false);
        bool tpCancelOnConflict = default(false);
        string actuator = default("");
        bool multicast = default(false);
        bool reject = default(false);
        bool dropAcks = default(false);
        bool dropFirstRenewalAck = default(false);
        bool corrupt = default(false);
        double restartAt @unit(s) = default(-1s);
        double blockFrom @unit(s) = default(-1s);
        double blockUntil @unit(s) = default(-1s);
        double stopAt @unit(s) = default(-1s);
        double processTime @unit(s) = default(200us);
        double offerInterval @unit(s) = default(400ms);
        double samplePeriod @unit(s) = default(10ms);
        @signal[sampleCreated](type=long);
        @signal[tpRejectedBytes](type=long);
        @signal[sampleAccepted](type=long);
        @signal[sampleDelay](type=simtime_t);
        @signal[subscriptionCount](type=long);
        @signal[subscribeSent](type=long);
        @signal[rebootDetected](type=long);
        @statistic[sampleCreated](record=count,vector);
        @statistic[tpRejectedBytes](record=vector);
        @statistic[sampleAccepted](record=count,vector);
        @statistic[sampleDelay](record=vector; unit=s);
        @statistic[subscriptionCount](record=vector);
        @statistic[subscribeSent](record=count,vector);
        @statistic[rebootDetected](record=count,vector);
    gates:
        input socketIn;
        output socketOut;
}
