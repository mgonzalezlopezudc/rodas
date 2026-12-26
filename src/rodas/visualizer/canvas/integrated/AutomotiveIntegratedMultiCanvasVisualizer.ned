// SPDX-License-Identifier: LGPL-3.0-or-later

package rodas.visualizer.canvas.integrated;

import inet.visualizer.canvas.integrated.IntegratedMultiCanvasVisualizer;
import rodas.visualizer.contract.IPacketExchangeVisualizer;
import rodas.visualizer.contract.IAutomotiveBusVisualizer;
import rodas.visualizer.contract.IAutomotiveEventChainVisualizer;

//
// Combines several automotive displays on the INET canvas. For example,
// set `numAutomotiveBusVisualizers` to two and select a different bus
// and module filter on each instance to follow a gateway transfer.
//
// @see ~AutomotiveIntegratedCanvasVisualizer, ~AutomotiveBusCanvasVisualizer
//
module AutomotiveIntegratedMultiCanvasVisualizer extends IntegratedMultiCanvasVisualizer
{
    parameters:
        int numPacketExchangeVisualizers = default(0);
        int numAutomotiveBusVisualizers = default(0);
        int numAutomotiveEventChainVisualizers = default(0);
        @display("bgb=,,#f4f7fa,#b8c5d0,1;i=rodas/vis_integrated");
    submodules:
        packetExchangeVisualizer[numPacketExchangeVisualizers]: <default("PacketExchangeCanvasVisualizer")> like IPacketExchangeVisualizer {
            parameters:
                @display("p=1330,700,row,260");
        }
        automotiveBusVisualizer[numAutomotiveBusVisualizers]: <default("AutomotiveBusCanvasVisualizer")> like IAutomotiveBusVisualizer {
            parameters:
                @display("p=1330,800,row,260");
        }
        automotiveEventChainVisualizer[numAutomotiveEventChainVisualizers]: <default("AutomotiveEventChainCanvasVisualizer")> like IAutomotiveEventChainVisualizer {
            parameters:
                @display("p=1330,900,row,260");
        }
}
