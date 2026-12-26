// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.automotive.diagnostics;
import inet.applications.contract.IApp;
import inet.common.SimpleModule;

simple DiagnosticApp extends SimpleModule like IApp
{
    parameters:
        @class(::inet::automotive::diagnostics::DiagnosticApp);
        @lifecycleSupport;
        bool server = default(false);
        string peer = default("gateway");
        string canAdapter = default("");
        int did = default(61840); // F190
        int target = default(4096);
        bool refuse = default(false);
        bool refuseOnce = default(false);
        string beforeActivation @enum(none,valid,badVersion) = default("none");
        @signal[headerNack](type=long);
        @statistic[headerNack](record=count,vector);
        double reconnectDelay @unit(s) = default(-1s); // Close after the first positive ACK and reconnect after this delay.
        double retryAfterRefusal @unit(s) = default(-1s);
        bool wildcard = default(false);
        double startTime @unit(s) = default(10ms);
        double interval @unit(s) = default(0s);
        double serviceTime @unit(s) = default(1ms);
        double pendingAt @unit(s) = default(45ms); // 50 ms server response deadline less a 5 ms adjustment.
        double p2 @unit(s) = default(70ms);
        double p2Star @unit(s) = default(5100ms);
        double routeTimeout @unit(s) = default(200ms);
        double inactivity @unit(s) = default(2s);
        @signal[ackDelay](type=simtime_t);
        @signal[responseDelay](type=simtime_t);
        @signal[rejection](type=long);
        @signal[timedOut](type=long);
        @signal[pendingResponse](type=long);
        @statistic[ackDelay](record=count,vector; unit=s);
        @statistic[responseDelay](record=count,vector; unit=s);
        @statistic[rejection](record=count,vector);
        @statistic[timedOut](record=count,vector);
        @statistic[pendingResponse](record=count,vector);
    gates:
        input socketIn;
        input canIn @directIn;
        output socketOut;
}

simple DiagnosticCan extends SimpleModule like IApp
{
    parameters:
        @class(::inet::automotive::diagnostics::DiagnosticCan);
        @lifecycleSupport;
        bool server = default(false);
        int did = default(61840);
        double changeValueAt @unit(s) = default(-1s); // Change the example value at DID 0x1234.
        string router = default("");
        double serviceTime @unit(s) = default(1ms);
        double pendingAt @unit(s) = default(45ms); // 50 ms server response deadline less a 5 ms adjustment.
        @signal[responseDelay](type=simtime_t);
        double p2 @unit(s) = default(70ms);
        double p2Star @unit(s) = default(5100ms);
        @signal[timedOut](type=long);
        @statistic[timedOut](record=count,vector);
        @signal[transportFailure](type=long);
        @statistic[responseDelay](record=count,vector; unit=s);
        @statistic[transportFailure](record=count,vector);
    gates:
        input socketIn;
        input localIn @directIn;
        input transportIn @directIn;
        output socketOut;
}

simple DiagnosticLoad extends SimpleModule like IApp
{
    parameters:
        @class(::inet::automotive::diagnostics::DiagnosticLoad);
        @lifecycleSupport;
        bool canBus = default(false);
        string traceFile = default(""); // Empty records releases in the Cmdenv log.
        string peer = default("gateway");
    gates:
        input socketIn;
        output socketOut;
}
