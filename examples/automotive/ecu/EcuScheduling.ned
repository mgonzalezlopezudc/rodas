//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.examples.automotive.ecu;

import rodas.applications.automotive.gateway.AutomotiveEcu;
import inet.common.scenario.ScenarioManager;
import inet.queueing.sink.PassivePacketSink;
import inet.queueing.source.ActivePacketSource;

// A foreground control input interrupts computation on the same ECU.
// The optional background source substitutes a packet for the periodic timer.
network EcuScheduling
{
    parameters:
        bool packetBackground = default(false);
        @display("bgb=620,360,#f4f7fa,#b8c5d0,1");
    submodules:
        scenarioManager: ScenarioManager {
            @display("p=120,55");
        }
        source: ActivePacketSource {
            packetRepresentation = "bytes";
            packetLength = 8B;
            packetData = 170;
            @display("p=120,165");
        }
        background: ActivePacketSource if packetBackground {
            packetLength = 2B;
            initialProductionOffset = 1ms;
            productionInterval = 100ms;
            @display("p=120,275");
        }
        ecu: AutomotiveEcu {
            @display("p=320,165;i=automotive/realistic/ecu");
        }
        sink: PassivePacketSink {
            @display("p=520,165");
        }
    connections:
        source.out --> ecu.in;
        background.out --> ecu.backgroundIn if packetBackground;
        ecu.out --> sink.in;
}
