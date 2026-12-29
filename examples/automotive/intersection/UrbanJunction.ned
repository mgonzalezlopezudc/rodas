// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.intersection;

import rodas.examples.automotive.emergency.CooperativeBraking;
import rodas.applications.automotive.sidelink.SidelinkPool;
import rodas.applications.its.DenmEventSource;

network UrbanJunction extends CooperativeBraking
{
    parameters:
        bool usePool = default(false);
        bool competingServices = default(false);
        moving = true;
    submodules:
        pool: SidelinkPool if usePool {
            source = "^.roadside.perception";
            destination = "^.car.perception";
            competitor = "^.observer.perception";
            sourceMobility = "^.roadside.mobility";
            destinationMobility = "^.car.mobility";
            @display("p=520,180");
        }
        alerts[density]: DenmEventSource if competingServices {
            denmModule = "^.traffic[" + string(index) + "].denm";
            triggerTime = 2.8s + index * 100us;
            repetitionInterval = 10ms;
            repetitionDuration = 600ms;
            radius = 500m;
        }
}
