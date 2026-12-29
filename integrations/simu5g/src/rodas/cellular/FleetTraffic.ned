// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.cellular;

import inet.applications.contract.IApp;

simple FleetTrace
{
    parameters:
        @class(FleetTrace);
        string trafficFile;
        string outputFile;
        bool direct = default(false);
}

// One client per car. Server and MEC applications forward the unchanged
// payload to the designated receiver, while ITS-G5 uses local broadcast.
simple FleetEndpoint like IApp
{
    parameters:
        @class(FleetEndpoint);
        bool direct = default(false);
        bool relay = default(false);
        string destination = default("server");
        double serviceTime @unit(s) = default(1ms);
    gates:
        input socketIn;
        output socketOut;
        input offer @directIn;
}
