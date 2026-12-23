// SPDX-License-Identifier: LGPL-3.0-or-later

package rodas.visualizer.canvas.integrated;

import inet.visualizer.canvas.integrated.IntegratedMultiCanvasVisualizer;
import rodas.visualizer.contract.IPacketExchangeVisualizer;
import rodas.visualizer.contract.IAutomotiveBusVisualizer;
import rodas.visualizer.contract.IAutomotiveEventChainVisualizer;

module AutomotiveIntegratedMultiCanvasVisualizer extends IntegratedMultiCanvasVisualizer
{
    parameters:
        int numPacketExchangeVisualizers = default(0);
        int numAutomotiveBusVisualizers = default(0);
        int numAutomotiveEventChainVisualizers = default(0);
    submodules:
        packetExchangeVisualizer[numPacketExchangeVisualizers]: <default("PacketExchangeCanvasVisualizer")> like IPacketExchangeVisualizer {
            parameters:
                @display("p=750,700,row,100");
        }
        automotiveBusVisualizer[numAutomotiveBusVisualizers]: <default("AutomotiveBusCanvasVisualizer")> like IAutomotiveBusVisualizer {
            parameters:
                @display("p=750,800,row,100");
        }
        automotiveEventChainVisualizer[numAutomotiveEventChainVisualizers]: <default("AutomotiveEventChainCanvasVisualizer")> like IAutomotiveEventChainVisualizer {
            parameters:
                @display("p=750,900,row,100");
        }
}
