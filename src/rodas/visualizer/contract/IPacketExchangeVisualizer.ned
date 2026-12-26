//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.visualizer.contract;
import inet.visualizer.contract.IVisualizer;

//
// Interface for displays that connect a sending module to the modules
// that received its packet. The selected signals determine which protocol
// layer the display observes.
//
// @see ~PacketExchangeCanvasVisualizer, ~ItsPacketExchangeCanvasVisualizer
//
moduleinterface IPacketExchangeVisualizer extends IVisualizer
{
    parameters:
        @display("i=rodas/vis_exchange");
}
