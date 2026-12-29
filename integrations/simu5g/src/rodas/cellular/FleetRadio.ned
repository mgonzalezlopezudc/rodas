// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.cellular;

import inet.common.SimpleModule;

// Slot-level Mode 2 broadcast for a changing set of radios. The destination
// in the traffic trace designates the observer of a broadcast, never a grant.
simple FleetRadio extends SimpleModule
{
    parameters:
        @class(FleetRadio);
        string mobilityFile;
        string trafficFile;
        string outputFile;
        string environment = default("highway"); // highway, urban, rural or tunnel
        int seed = default(1);

        int numerology = default(1); // 0, 1 or 2
        string poolBitmap = default("1"); // repeat within a 100 ms reservation period
        int subchannels = default(5); // each contains 10 PRBs
        int mcs = default(13); // TS 38.214 table 5.1.3.1-1 indices 4, 13 and 21
        int bearerOverheadBytes = default(8);
        double packetDelayBudget @unit(s) = default(20ms);
        double keepProbability = default(0.5);
        double rsrpThresholdDbm = default(-112);
        bool blindRepeat = default(true);
        double repeatCbrLimit = default(0.8);
        double busyThresholdDbm = default(-94);

        double frequency @unit(Hz) = default(5.9GHz);
        double transmitPowerDbm = default(23);
        double noiseFigureDb = default(9);
        double streetWidth @unit(m) = default(20m);
        double tunnelLossDb = default(8);
        bool shadowing = default(true);
        bool fading = default(true);
}
