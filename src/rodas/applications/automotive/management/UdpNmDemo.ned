// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.automotive.management;
import inet.applications.contract.IApp;
simple UdpNmDemo like IApp
{
    parameters:
        @class(::inet::can::UdpNmDemo);
        bool client = default(false);
        string peer;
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
