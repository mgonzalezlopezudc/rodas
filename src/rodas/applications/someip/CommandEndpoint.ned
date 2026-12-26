// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.someip;
import inet.applications.contract.IApp;
import inet.common.SimpleModule;

simple CommandEndpoint extends SimpleModule like IApp
{
    parameters:
        @class(CommandEndpoint);
        @lifecycleSupport;
        bool canBus = default(false);
        string relay = default("");
        int canId = default(256);
        double deadline @unit(s) = default(2ms);
        @signal[actuated](type=long);
        @signal[late](type=long);
        @signal[delay](type=simtime_t);
        @statistic[actuated](record=count,vector);
        @statistic[late](record=count,vector);
        @statistic[delay](record=vector; unit=s);
    gates:
        input socketIn;
        input localIn @directIn;
        output socketOut;
}
