//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.environment.sumo;

import inet.environment.common.PhysicalEnvironment;

//
// Makes moving vehicles available to radio propagation models as obstacles. A
// vehicle can obstruct a path even when it carries no radio and the simulation
// runs without a graphical display.
//
// At each new snapshot from ~SumoScenarioManager, the module updates the
// vehicles alongside any fixed objects in ~PhysicalEnvironment. Leave
// `objectCache` unset because the vehicles move.
//
// The default car consists of an aluminium body (4.5 m by 1.82 m by 0.90 m) and
// a glass cabin on top (2.85 m by 1.55 m by 0.62 m). Both boxes follow the
// front bumper and heading. These dimensions are model assumptions.
//
// To change the shape, give `vehicleGeometry` a vehicle entry keyed by SUMO
// `type`. Specify `bodyLength`, `bodyWidth`, `bodyHeight`, `bodyOffset`,
// `cabinLength`, `cabinWidth`, `cabinHeight` and `cabinOffset` in metres. The
// offsets measure signed longitudinal distances from the front bumper. Unlisted
// types retain the default shape.
//
// @see ~PhysicalEnvironment, ~SumoScenarioManager
//
module SumoPhysicalEnvironment extends PhysicalEnvironment
{
    parameters:
        string sumoManagerModule = default("^.sumoManager"); // Module path of the coordinating ~SumoScenarioManager supplying live vehicle poses
        xml vehicleGeometry = default(xml("<vehicles/>")); // Optional per-type geometry in metres; unspecified types use the default car
        @class(SumoPhysicalEnvironment);
        @display("i=rodas/sumo_environment");
}
