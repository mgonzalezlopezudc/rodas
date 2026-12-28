// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.showcases.automotive.trailer;

import rodas.node.can.CanNode;
import rodas.physicallayer.wired.can.CanBus;
import rodas.visualizer.canvas.automotive.AutomotiveBusCanvasVisualizer;

// Keep the port order of the reconnection example. The monitor is passive.
network TrailerShowcase
{
    parameters:
        @display("bgb=920,428,#edf4f4");
        @figure[banner](type=rectangle; pos=0,0; size=920,58; fillColor=#193950; lineOpacity=0);
        @figure[title](type=text; pos=22,16; text="The missing three bytes"; font=Sans,15,bold; color=#ffffff);
        @figure[key](type=text; pos=479,21; text="J1939 broadcast     /     Two listeners on one CAN bus"; font=Sans,10; color=#bce9e5);
        @figure[sender](type=text; pos=82,94; anchor=c; text="Trailer"; font=Sans,10,bold; color=#007f79);
        @figure[receivers](type=text; pos=320,94; anchor=c; text="Listeners"; font=Sans,10,bold; color=#007f79);
        @figure[role](type=text; pos=82,389; anchor=c; text="Rival claimant"; font=Sans,10,bold; color=#904120);
        @figure[observer](type=text; pos=377,389; anchor=c; text="Passive tap"; font=Sans,10,bold; color=#007f79);
        @figure[submodules];
    submodules:
        bus: CanBus { @display("p=225,234"); }
        source: CanNode { @display("p=82,132;i=automotive/realistic/gateway"); }
        target: CanNode { @display("p=240,132;i=automotive/realistic/ecu"); }
        second: CanNode { @display("p=377,132;i=automotive/realistic/ecu"); }
        brake: CanNode { @display("p=82,327;i=automotive/realistic/controller"); }
        actuator: CanNode { @display("p=240,327;i=rodas/brake_actuator"); }
        monitor: CanNode { @display("p=377,327;i=automotive/realistic/monitor"); }
        activity: AutomotiveBusCanvasVisualizer {
            displayBus = true;
            panelPosition = "435 118";
            @display("p=670,333;is=s");
        }
    connections:
        source.cang[0] <--> bus.port++;
        target.cang[0] <--> bus.port++;
        second.cang[0] <--> bus.port++;
        brake.cang[0] <--> bus.port++;
        actuator.cang[0] <--> bus.port++;
        monitor.cang[0] <--> bus.port++;
}
