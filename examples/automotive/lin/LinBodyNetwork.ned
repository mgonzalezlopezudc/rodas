//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.examples.automotive.lin;

import rodas.linklayer.lin.LinBus;
import rodas.linklayer.lin.LinNode;
import rodas.visualizer.contract.IAutomotiveBusVisualizer;

network LinBodyNetwork
{
    parameters:
        @display("bgb=510,310,#f4f7fa,#b8c5d0,1");
    submodules:
        busVisualizer: <default("")> like IAutomotiveBusVisualizer if typename != "" {
            @display("p=415,90;is=vs");
        }
        master: LinBus {
            frameIds = [0x12, 0x23];
            dataLengths = [2, 4];
            @display("p=250,90;i=automotive/realistic/controller");
        }
        door: LinNode {
            frameId = 0x12;
            data = default([0x10, 0xF5]);
            @display("p=100,230;i=automotive/realistic/door");
        }
        mirror: LinNode {
            frameId = 0x23;
            data = default([0x4A, 0x55, 0x93, 0xE5]);
            @display("p=250,230;i=automotive/realistic/mirror");
        }
        monitor: LinNode {
            @display("p=400,230;i=automotive/realistic/monitor");
        }
    connections:
        master.port++ <--> door.bus;
        master.port++ <--> mirror.bus;
        master.port++ <--> monitor.bus;
}
