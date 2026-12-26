// SPDX-License-Identifier: LGPL-3.0-or-later

package rodas.visualizer.canvas.automotive;

import inet.visualizer.base.VisualizerBase;
import rodas.visualizer.contract.IAutomotiveBusVisualizer;

//
// Displays activity on a CAN, LIN or FlexRay bus in Qtenv.
//
// Set `displayBus` to true, choose the `busType` and limit `moduleFilter`
// to the network of interest. For example, follow the CAN bus feeding a
// gateway separately from its FlexRay output. Each panel observes signals
// from the chosen modules without sending traffic.
//
simple AutomotiveBusCanvasVisualizer extends VisualizerBase like IAutomotiveBusVisualizer
{
    parameters:
        bool displayBus = default(false);
        string busType = default("CAN"); // CAN, LIN or FlexRay
        string moduleFilter = default("**"); // pattern matched against the source module's full path
        string panelPosition = default("20 20"); // canvas x and y coordinates
        @class(AutomotiveBusCanvasVisualizer);
        @display("i=rodas/vis_bus");
}
