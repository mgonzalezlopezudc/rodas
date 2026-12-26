// SPDX-License-Identifier: LGPL-3.0-or-later

package rodas.visualizer.contract;
import inet.visualizer.contract.IVisualizer;

// Displays observations from an automotive bus model.
moduleinterface IAutomotiveBusVisualizer extends IVisualizer
{
    parameters:
        @display("i=rodas/vis_bus");
}
