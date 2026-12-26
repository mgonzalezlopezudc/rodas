//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.visualizer.osg.common;

import rodas.visualizer.base.PacketExchangeVisualizerBase;
import rodas.visualizer.contract.IPacketExchangeVisualizer;

//
// Draws a fading arc for the latest matched delivery per directed node pair.
// Each arc follows its endpoints. Offsets attach it to the displayed models
// without changing the radio geometry. The arc is a delivery annotation.
// For a sender pulse without a corresponding reception, use the canvas view.
//
// @see ~PacketExchangeCanvasVisualizer, ~PacketExchangeVisualizerBase
//
simple PacketExchangeOsgVisualizer extends PacketExchangeVisualizerBase like IPacketExchangeVisualizer
{
    parameters:
        string lineColor = default("#00c7b1"); // Arc color
        double lineWidth = default(3); // Arc width in pixels
        double senderOffsetX @unit(m) = default(0m); // Forward distance from the sender's mobility reference
        double senderOffsetZ @unit(m) = default(0m); // Height above the sender's mobility reference
        double receiverOffsetZ @unit(m) = default(0m); // Height above the receiving node
        @class(PacketExchangeOsgVisualizer);
        @display("i=rodas/vis_exchange");
}
