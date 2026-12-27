// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.canapp;
simple J1939Dm1App extends J1939App
{
    parameters:
        @class(::inet::can::J1939Dm1App);
        pgn = default(0xfeca);
        string dm1Codes = default("100:3:1");
        @signal[dm1Received](type=long);
        @statistic[dm1Received](record=count,vector; interpolationmode=none);
}
