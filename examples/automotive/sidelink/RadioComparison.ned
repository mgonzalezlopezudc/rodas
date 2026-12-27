// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.sidelink;

import rodas.examples.automotive.connected.ConnectedVehicle;
import rodas.applications.its.DenmEventSource;
import rodas.applications.automotive.sidelink.SidelinkPool;

network RadioComparison extends ConnectedVehicle
{
    parameters:
        bool sidelink = default(true);
        bool competing = default(false);
        bool transmittingReceiver = default(false);
        *.denm.sidelinkModule = this.sidelink ? "^.^.pool" : "";
    submodules:
        pool: SidelinkPool if sidelink;
        warning[10]: DenmEventSource {
            denmModule = "^.front.denm";
            triggerTime = 210ms + index * 100ms;
            radius = 500m;
            repetitionInterval = 0s;
        }
        other[11]: DenmEventSource if competing {
            denmModule = parent.transmittingReceiver ? "^.rear.denm" : "^.middle.denm";
            triggerTime = 110ms + index * 100ms;
            radius = 500m;
            repetitionInterval = 0s;
        }
}
