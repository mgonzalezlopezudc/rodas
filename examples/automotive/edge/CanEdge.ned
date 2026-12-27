// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.edge;

import rodas.node.can.CanNode;
import rodas.physicallayer.wired.can.CanBus;

network CanEdge
{
    submodules:
        bus: CanBus;
        source[3]: CanNode;
        sink: CanNode;
    connections:
        for i=0..2 {
            source[i].cang[0] <--> bus.port++;
        }
        sink.cang[0] <--> bus.port++;
}
