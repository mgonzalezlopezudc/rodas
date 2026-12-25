//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.flexray;

import inet.common.scenario.ScenarioManager;
import rodas.examples.flexray.FlexRayCluster;
import rodas.visualizer.contract.IAutomotiveBusVisualizer;

// Shared three-ECU cluster for the controlled FlexRay showcase configurations.
network FlexRayShowcase extends FlexRayCluster
{
    parameters:
        bool hasScenarioManager = default(false);
    submodules:
        busVisualizer: <default("")> like IAutomotiveBusVisualizer if typename != "" {
            @display("p=525,45;is=vs");
        }
        scenarioManager: ScenarioManager if hasScenarioManager {
            @display("p=525,230;is=s");
        }
}
