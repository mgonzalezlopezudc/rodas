// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.automotive.sidelink;

import inet.common.SimpleModule;

// Experimental Mode 2 resource grid. One periodic broadcast per station,
// four candidate slots after generation and two frequency subchannels.
simple SidelinkPool extends SimpleModule
{
    parameters:
        string source = default("^.front.denm");
        string destination = default("^.rear.denm");
        string competitor = default("^.middle.denm");
        string sourceMobility = default("^.front.mobility");
        string destinationMobility = default("^.rear.mobility");
        double decodeRange @unit(m) = default(200m);
        bool hidden = default(false);
        bool randomSelection = default(false);
        int preference = default(0); // First candidate in the deterministic control
        int rivalPreference = default(0);
        @class(::inet::automotive::SidelinkPool);
        @signal[reservation](type=long);
        @signal[resource](type=long);
        @signal[otherResource](type=long);
        @signal[range](type=double);
        @signal[overlap](type=long);
        @signal[outcome](type=long);
        @statistic[reservation](record=vector);
        @statistic[resource](record=vector);
        @statistic[otherResource](record=vector);
        @statistic[range](unit=m; record=vector);
        @statistic[overlap](record=vector);
        @statistic[outcome](record=vector);
    gates:
        input in @directIn;
}
