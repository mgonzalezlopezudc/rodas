//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.visualizer.contract;
import inet.visualizer.contract.IVisualizer;

// Visualizes observations from an automotive warning and actuator scenario.
moduleinterface IAutomotiveEventChainVisualizer extends IVisualizer
{
    parameters:
        @display("i=rodas/vis_eventchain");
}
