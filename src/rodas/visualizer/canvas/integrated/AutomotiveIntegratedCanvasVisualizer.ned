// SPDX-License-Identifier: LGPL-3.0-or-later

package rodas.visualizer.canvas.integrated;

import inet.visualizer.canvas.integrated.IntegratedCanvasVisualizer;
import rodas.visualizer.contract.IPacketExchangeVisualizer;
import rodas.visualizer.contract.IAutomotiveBusVisualizer;
import rodas.visualizer.contract.IAutomotiveEventChainVisualizer;

module AutomotiveIntegratedCanvasVisualizer extends IntegratedCanvasVisualizer
{
    parameters:
        @display("bgb=,,#f4f7fa,#b8c5d0,1");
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
