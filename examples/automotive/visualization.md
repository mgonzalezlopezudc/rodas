# Following packets on the Qtenv canvas

At 0.8 s the relay has already forwarded the warning. You can see radio
traffic around it, yet neither orange arrow ends there. The canvas shows
activity at three layers. Only an application that accepts the warning gets an
orange arrow.

With the [extended RODAS build](../../README.md#extended-framework) active,
run the following from the repository root.

```sh
cd showcases/wireless/itsg5
rodas --release -u Qtenv -c DenmLayers -r 0
```

Open the network's 2D canvas. Run until 0.8 s, then hover over the two
orange arrows. At 750 ms the roadside station submitted a Decentralized
Environmental Notification Message (DENM), a warning intended for a
specific geographic area.

| Station | Delay from submission | What happened |
| --- | ---: | --- |
| `relay` | 0.248 ms | Forwarded the packet from outside the destination area |
| `vehicle` | 0.663 ms | Accepted the warning and broadcast the packet |
| `receiver` | 1.079 ms | Accepted the same warning |

The gold ring identifies the station that most recently passed a packet
to the radio for forwarding.

![One warning with two service deliveries and several radio hops](../../showcases/wireless/itsg5/doc/figures/denm-layers.png)

INET shows recent radio activity in olive and medium access control
(MAC) activity in cyan. These links include other traffic. Use the
packet capture or event log to attribute an individual hop to a warning.
The curves above them join the origin to each accepting service. They
follow the stations as they move. Curvature and fading are drawing
choices, and the reported delays use simulation timestamps.

## Views to compare

Run the command above from the indicated directory, replacing the
configuration name. For the intersection and corridor add `-f intersection.ini`.
The SUMO views use the included road and route files.

| Directory | Configuration | Pause near | What to look for |
| --- | --- | --- | --- |
| `showcases/wireless/itsg5` | `DenmGeoBroadcast` | 1.1 s | Repeating a warning increases submissions without another service acceptance. |
| Same | `CamMoving` | 1.2 s | One cooperative awareness message (CAM) reaches multiple stations. |
| `showcases/wireless/itsg5/sumo` | `IntersectionVisualized` | 1.11 s | Match the lane map (MAPEM) to the signal state and timing (SPATEM). These messages have separate histories. |
| Same | `CorridorPriorityVisualized` | 2.01 s | Both side roads are yellow after a single CAM triggered priority at two signals. |
| Same | `Profile1Visualized` | 0.84 s | The endpoints move with SUMO vehicles. |
| `showcases/wireless/itsg5/highway` | `HighwayEmbeddedVisualized` | 4.28 s | A short display lifetime keeps successive broadcasts legible. |
| `showcases/can/arbitration` | `PriorityArbitrationVisualized` | 10.5 ms | Compare arbitration bids, wins and losses with the latest transmitted and received IDs. |
| `examples/automotive/lin` | `NominalVisualized`, `MissingVisualized` | 11 ms | Compare a completed frame with the missing door response reported at the 10 ms slot boundary. |
| `showcases/flexray/scheduling` | `EarlierSlotOccupiedVisualized` | 85 ms | The latest frame carries its own slot and cycle. The controllers have since advanced. |
| `examples/automotive/someip` | `EchoVisualized`, `NoReplyVisualized` | 22 ms | Compare request and response names. Discovery can succeed even when a provider suppresses replies. |
| `examples/automotive/platform` | `DomainVisualized`, `DomainOutageVisualized`, `DomainCutSingleVisualized` | 813 ms | Follow the rear car's brake command and compare the two failure points. |

In a bus panel, orange marks the most recent event category. An outline
identifies the latest CAN or FlexRay transmitter or the LIN header source.
Each row has its own timestamp. A receiver can still show the previous
frame while the next one is being sent. Hover over a row for its source.
The FlexRay display samples live slot events across controllers. Use the
event recorder for a complete schedule or per-channel history.

In SOME/IP, each teal curve ends at a UDP socket delivery. A socket can
receive a message that the service later rejects. Check the message name
because the last server-to-client message can still be a discovery offer.

## Following a command across packet boundaries

![Brake warning, ECU, actuator and parallel Ethernet receipt](platform/domain-canvas.png)

In `DomainVisualized`, the rear car creates a new Controller Area Network
(CAN) command from a radio warning. OMNeT++ assigns copies of the radio
message the same packet tree ID. The new CAN command belongs to a
different tree, so the display needs another way to connect the events.

```mermaid
flowchart LR
    W["Received warning"] --> B["BrakeCanApp<br/>creates command"]
    B --> C["CAN frame"]
    C --> E["Electronic control unit<br/>processes command"]
    E --> G["CanGateway"]
    G --> F["FlexRay slot 3<br/>BrakeActuator"]
    G --> M["Ethernet monitor"]
    F --> S["SUMO speed request"]
```

The packet attached to `brakeCommandSerial` links the warning to the
new command. `AutomotiveEventChainCanvasVisualizer` then matches the
creation time in milliseconds and serial number from the eight-byte
command. It tracks the job ID as the electronic control unit (ECU)
processes the command and follows both gateway outputs.

A new command clears the previous downstream rows.
The panel keeps only the latest command. An empty row means the panel has
seen no matching observation.

In the nominal run, the monitor verified its parallel Ethernet copy at
811.491 ms and the actuator accepted the FlexRay command at 812.146 ms.
In `DomainCutSingleVisualized`, only the Ethernet copy reaches its
destination. In `DomainOutageVisualized`, the gateway drops the input
before making either copy. Check the actuator row before interpreting
a change in speed. SUMO also responds to traffic and acceleration limits.

## Reusing the visualizers

Use the RODAS [AutomotiveIntegratedCanvasVisualizer](../../src/rodas/visualizer/canvas/integrated/AutomotiveIntegratedCanvasVisualizer.ned)
for a canvas with packet, bus and control displays. The
[SOME/IP example](someip/SomeIpNetwork.ned) declares this module as
`visualizer`. To connect its packet display to the sending and receiving
applications, add these settings to the INI file.

```ini
*.visualizer.packetExchangeVisualizer.typename = "PacketExchangeCanvasVisualizer"
*.visualizer.packetExchangeVisualizer.displayExchanges = true
*.visualizer.packetExchangeVisualizer.moduleFilter = "**.app[0]"
*.visualizer.packetExchangeVisualizer.startSignal = "packetSent"
*.visualizer.packetExchangeVisualizer.endSignal = "packetReceived"
*.visualizer.packetExchangeVisualizer.displayDelays = true
*.visualizer.packetExchangeVisualizer.displayCounters = true
*.visualizer.packetExchangeVisualizer.panelPosition = "205 292"
```

In a network that wraps this canvas inside a larger visualizer, include
the canvas submodule name in the path. For example, a submodule called
`canvasVisualizer` places the delay setting at
`*.visualizer.canvasVisualizer.packetExchangeVisualizer.displayDelays`.
The standard INET canvas by itself lacks the three RODAS submodules.

Both signals must carry an INET `Packet` and come from modules inside
network nodes. Choose a start signal with one origin per tree. A retry
using the same tree replaces the previous start time. Use `senderFilter`
and `receiverFilter` for nodes, `packetFilter` for submitted packets and
`moduleFilter` for both signal sources. An empty `endSignal` gives a
sender pulse only. By default the layer keeps 512 submissions
(`maxSubmissions`) and draws the latest delivery for each of up to eight
directed pairs (`maxExchanges`). A match requires the original submission to
remain in memory and its sender to remain in the simulation. The counters survive fading.
Use result statistics for complete counts.

For several independent signal pairs, set `numPacketExchangeVisualizers`
on `AutomotiveIntegratedMultiCanvasVisualizer` and configure each
`packetExchangeVisualizer[i]`. Assign different `panelIndex` values to
separate the counters. The ITS preset `ItsPacketExchangeCanvasVisualizer`
groups CAM and DENM and adds MAPEM and SPATEM when
`displayIntersectionMessages` is enabled. Its child modules are named
`cam`, `denm`, `mapem` and `spatem`.

The integrated canvas also accepts `automotiveBusVisualizer` with type
`AutomotiveBusCanvasVisualizer` and `automotiveEventChainVisualizer` with
type `AutomotiveEventChainCanvasVisualizer`. Enable `displayBus` and select
`busType` (`CAN`, `LIN` or `FlexRay`), or enable `displayEventChain` and
configure the source paths for the domain-controller brake application.
The scene visualizer owns projection and animation speed. All three
observers use the configured subject and draw on the target canvas.
The integrated slots are empty by default. Use the original SUMO
configurations when reproducing experiments that depend on dynamically
allocated module IDs.
