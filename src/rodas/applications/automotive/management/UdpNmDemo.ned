// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.automotive.management;
import inet.applications.contract.IApp;
simple UdpNmDemo like IApp
{
    parameters:
        int nmNodeId = default(-1); // 0..255 enables the eight-byte NM profile
        int nmClusters = default(0); // Local partial network mask, zero disables filtering
        bool nodeDetection = default(false);
        double repeatRequestAt @unit(s) = default(-1s);
        @class(::inet::can::UdpNmDemo);
        double repeatTime @unit(s) = default(20ms);
        double waitSleepTime @unit(s) = default(10ms);
        bool client = default(false);
        string peer; // Unicast peer or multicast group address.
        string multicastInterface = default("eth0");
        int port = default(30490);
        double cycleTime @unit(s) = default(5ms);
        double holdTime @unit(s) = default(30ms);
        double timeoutTime @unit(s) = default(15ms);
        @signal[udpState](type=long);
        @statistic[udpState](record=vector);
        @signal[udpSent](type=long);
        @statistic[udpSent](record=vector,count);
        @signal[udpResponseDelay](type=simtime_t);
        @statistic[udpResponseDelay](record=vector,count);
    gates:
        input socketIn;
        output socketOut;
}
