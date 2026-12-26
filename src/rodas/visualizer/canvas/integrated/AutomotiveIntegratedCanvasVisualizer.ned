// SPDX-License-Identifier: LGPL-3.0-or-later

package rodas.visualizer.canvas.integrated;

import inet.visualizer.canvas.integrated.IntegratedCanvasVisualizer;
import rodas.visualizer.contract.IPacketExchangeVisualizer;
import rodas.visualizer.contract.IAutomotiveBusVisualizer;
import rodas.visualizer.contract.IAutomotiveEventChainVisualizer;

//
// Adds optional automotive displays to the INET canvas. Set the `typename`
// of a submodule to display packet deliveries, bus activity or the stages
// of a brake command. An empty type leaves that display out of the network.
//
// @see ~AutomotiveIntegratedMultiCanvasVisualizer
//
module AutomotiveIntegratedCanvasVisualizer extends IntegratedCanvasVisualizer
{
    parameters:
        @display("bgb=,,#f4f7fa,#b8c5d0,1;i=rodas/vis_integrated");
    submodules:
        packetExchangeVisualizer: <default("")> like IPacketExchangeVisualizer if typename != "" {
            parameters:
                @display("p=750,700");
        }
        automotiveBusVisualizer: <default("")> like IAutomotiveBusVisualizer if typename != "" {
            parameters:
                @display("p=750,800");
        }
        automotiveEventChainVisualizer: <default("")> like IAutomotiveEventChainVisualizer if typename != "" {
            parameters:
                @display("p=750,900");
        }
}
