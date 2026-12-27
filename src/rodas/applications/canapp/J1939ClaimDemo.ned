// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.canapp;
// Illustrative NAME conflict experiment, not a complete J1939-81 implementation.
simple J1939ClaimDemo extends CanApp
{
    parameters:
        @class(::inet::can::J1939ClaimDemo);
        frameFormat = "ceff";
        string controllerName = default("1");
        string peerName = default("0");
        int preferredAddress = default(128);
        int alternativeAddress = default(129);
        double connectAt @unit(s) = default(0s);
        double disconnectAt @unit(s) = default(-1s);
        double reconnectAt @unit(s) = default(-1s);
        double directAt @unit(s) = default(-1s);
        double claimWait @unit(s) = default(100ms); // experimental, not normative
        @signal[claimedAddress](type=long);
        @statistic[claimedAddress](record=vector; interpolationmode=none);
        @signal[directedDelivery](type=long);
        @statistic[directedDelivery](record=count,vector; interpolationmode=none);
}
