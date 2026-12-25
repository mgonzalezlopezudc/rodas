//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.examples.automotive.lin;

import inet.common.scenario.ScenarioManager;
import rodas.linklayer.lin.LinBus;
import rodas.linklayer.lin.LinNode;

network LinScheduledNetwork
{
    parameters:
        @display("bgb=650,290,#f4f7fa,#b8c5d0,1");
    submodules:
        scenarioManager: ScenarioManager {
            @display("p=105,65");
        }
        master: LinBus {
            @display("p=325,65;i=automotive/realistic/controller");
        }
        leftDoor: LinNode {
            @display("p=100,205;i=automotive/realistic/door");
            frameId = 0x12;
            eventId = 0x20;
            data = [0, 0x10];
        }
        rightDoor: LinNode {
            @display("p=250,205;i=automotive/realistic/door");
            frameId = 0x23;
            eventId = 0x20;
            data = [0, 0x20];
        }
        lamp: LinNode {
            @display("p=400,205;i=automotive/realistic/lamp");
            frameId = 7;
            data = [1];
            classicChecksum = true;
        }
        monitor: LinNode {
            @display("p=550,205;i=automotive/realistic/monitor");
        }
    connections:
        master.port++ <--> leftDoor.bus;
        master.port++ <--> rightDoor.bus;
        master.port++ <--> lamp.bus;
        master.port++ <--> monitor.bus;
}
