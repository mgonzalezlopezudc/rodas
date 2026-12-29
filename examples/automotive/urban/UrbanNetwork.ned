// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.urban;

import rodas.examples.automotive.intersection.UrbanJunction;
import rodas.examples.automotive.perception.PedestrianStation;

// The inherited car retains the full CAN, zonal Ethernet and brake chain.
network UrbanNetwork extends UrbanJunction
{
    submodules:
        roadside2: PedestrianStation {
            roadsideUnit = true;
            stationId = 103;
        }
}
