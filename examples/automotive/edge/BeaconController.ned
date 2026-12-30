// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.edge;

import inet.common.scenario.ScenarioManager;

module BeaconController extends MonitoredPlcaHost
{
    submodules:
        fault: ScenarioManager;
}
