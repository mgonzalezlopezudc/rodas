//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.visualizer.common;

import rodas.visualizer.contract.IPacketExchangeVisualizer;

//
// Places a packet exchange display on the canvas when a compatible
// visualizer is available. The subject selects the modules to observe.
// The target selects the canvas on which to draw the exchanges.
//
// @see ~PacketExchangeCanvasVisualizer
//
module PacketExchangeVisualizer like IPacketExchangeVisualizer
{
    parameters:
        string visualizationTargetModule = default("^");
        string visualizationSubjectModule = default("^");
        @display("bgb=300,200,#f4f7fa,#b8c5d0,1;i=rodas/vis_exchange");
    submodules:
        canvasVisualizer: <default(firstAvailableOrEmpty("PacketExchangeCanvasVisualizer"))> like IPacketExchangeVisualizer if typename != "" {
            visualizationTargetModule = default(absPath(parent.visualizationTargetModule));
            visualizationSubjectModule = default(absPath(parent.visualizationSubjectModule));
            @display("p=150,85");
        }
}
