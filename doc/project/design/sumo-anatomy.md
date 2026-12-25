# How SUMO traffic becomes a wireless network

A car can appear on the map without transmitting a single packet.
Eclipse SUMO determines where each road user moves. RODAS reads the road
state at regular intervals and can connect selected vehicles and people
to simulated network hosts in INET. A **snapshot** contains the observations
from one traffic step. A **binding** connects a SUMO identifier to a
mobility module that supplies the host's position and orientation.

In the [crossing showcase](../../../showcases/mobility/sumo/doc/index.rst),
`PedestrianMarkers` displays `walker` as a moving symbol.
`PedestrianBeacon` gives the same pedestrian a Wi-Fi host that sends
one UDP broadcast. In both cases SUMO decides when the pedestrian stops,
crosses and arrives. The radio model only runs for equipped road users.

See the [SUMO user guide](../../src/users-guide/ch-sumo.rst) for setup,
the [developer guide](../../src/developers-guide/ch-sumo.rst) for the code
and [model architecture](sumo-model-architecture.md) for event ordering.

## A car passing a roadside unit

In the roadside showcase, `SumoNodeManager` creates a Wi-Fi host when a car first appears in the snapshot. Its application sends a UDP broadcast 50 ms after creation and every 500 ms thereafter. As the car moves, the distances between the antennas change. INET uses those positions to model propagation and decide which broadcasts the fixed roadside unit receives. [Roadside network](../../../showcases/mobility/sumo/roadside/SumoRoadsideTelemetry.ned) · [Roadside configuration](../../../showcases/mobility/sumo/roadside/common.ini) · [Showcase guide](../../../showcases/mobility/sumo/doc/index.rst)

```mermaid
flowchart TD
    Traffic["Eclipse SUMO road traffic"] -->|"Vehicle samples via SumoSession"| Manager["SumoScenarioManager"]
    Manager -->|"stepCompleted signal"| Nodes["SumoNodeManager"]
    Nodes -->|"Creates host"| Car
    Manager -->|"Updates pose"| Mobility
    subgraph Car["INET host for the car"]
        Mobility["SumoMobility"] -->|"Antenna pose"| Radio["Wi-Fi radio"]
        App["UDP telemetry app"] -->|"Through the packet stack"| Radio
    end
    Radio -->|"Wi-Fi through the INET radio medium"| Receiver["Fixed roadside unit"]
```

In the 14 s roadside comparison, the fixed receiver got 11 packets
from each of the two cars. Compare the receiver's total of 22 with the
vehicles' send counts. The host can keep broadcasting while it is too
far from the receiver for the transmission to succeed.

## Which component supplies the position?

`SumoScenarioManager` owns the selected session adapter, as shown by the filled diamond. The association with `SumoMobility` represents a lookup by vehicle ID. For example, the basic showcase binds the host `lead` to the SUMO vehicle whose ID is `lead`. The antenna queries the same `IMobility` interface it uses for other motion models. The position and orientation together are called the pose. [Manager declaration](../../../src/rodas/mobility/sumo/SumoScenarioManager.h) · [Mobility declaration](../../../src/rodas/mobility/sumo/SumoMobility.h) · [Basic configuration](../../../showcases/mobility/sumo/basic/omnetpp.ini)

```mermaid
classDiagram
    direction TB
    class SumoSession {
        <<abstract>>
    }
    SumoSession <|-- SumoTraCISession
    SumoSession <|-- SumoEmbeddedSession
    SumoScenarioManager *-- "0..1" SumoSession : session
    SumoScenarioManager -- "0..*" SumoMobility : binds by vehicle ID
    SumoNodeManager --> SumoScenarioManager : subscribes to stepCompleted
    MobilityBase <|-- SumoMobility
    UdpSink <|-- SumoHazardWarningApp
    SumoHazardWarningApp --> SumoMobility : requests speed changes
```

| Part | Place in the model |
| --- | --- |
| `SumoScenarioManager` | Advances SUMO and publishes the latest traffic snapshot, including configured signal and detector data. It queues commands for submission after a traffic step. [NED](../../../src/rodas/mobility/sumo/SumoScenarioManager.ned) · [Snapshot definition](../../../src/rodas/mobility/sumo/SumoScenarioManager.h) |
| `SumoSession` | The C++ interface the manager uses to run SUMO, make observations, and apply commands. `SumoTraCISession` starts a headless child and connects over SUMO's Traffic Control Interface (TraCI). `SumoEmbeddedSession` runs SUMO in the simulation process through `libsumo`. Both adapters share the vehicle sampling code. [Session interface](../../../src/rodas/mobility/sumo/SumoSession.h) · [TraCI adapter](../../../src/rodas/mobility/sumo/SumoTraCISession.cc) · [Embedded adapter](../../../src/rodas/mobility/sumo/embedded/SumoEmbeddedSession.cc) · [Shared sampler](../../../src/rodas/mobility/sumo/SumoObservationReader.h) |
| `SumoMobility` | Finds the manager through `sumoManagerModule` and registers under `vehicleId`. The antenna reads pose through `IMobility`. Applications can query the sampled approach and request a speed change or detour for the bound vehicle. [NED](../../../src/rodas/mobility/sumo/SumoMobility.ned) · [C++](../../../src/rodas/mobility/sumo/SumoMobility.cc) |
| `SumoNodeManager` | Creates and removes hosts in the parent network’s `vehicle[]` and `pedestrian[]` arrays when configured. The configured host types supply applications and network interfaces. [NED](../../../src/rodas/node/sumo/SumoNodeManager.ned) · [C++](../../../src/rodas/node/sumo/SumoNodeManager.cc) |
| `SumoHazardWarningApp` | A showcase application that receives UDP on the configured warning port. With `respondToWarning` enabled, it asks the host's `SumoMobility` to request `warningSpeed` from SUMO. [Application](../../../src/rodas/applications/sumo/SumoHazardWarningApp.cc) · [Hazard-warning configuration](../../../showcases/mobility/sumo/hazardwarning/omnetpp.ini) |

### Select a backend

The standalone [RODAS build](../../../README.md#build-on-linux) links both
SUMO backends. Set `*.sumoManager.backend = "traci"` to run SUMO as a
separate process or `"embedded"` to run it in the simulator process.
Both use the same observation reader. Compare the same routes, step
size and SUMO seed when switching backends.

Older instructions refer to the integrated INET features `SumoTraCI`,
`SumoEmbedded` and `SumoShowcases`. That feature registry belongs to
the [original project](../../../COMPATIBILITY.md). RODAS selects the
backend at run time.

## How a vehicle gets an INET host

| Example | How it gets a host | What appears in the simulation |
| --- | --- | --- |
| `lead` and `follow` in the basic showcase | NED declares the two `AdhocHost` modules. The INI configuration gives each `SumoMobility` its SUMO ID. | The hosts exist from initialization and use their configured positions until the first sample. [Basic network](../../../showcases/mobility/sumo/basic/SumoVehicles.ned) · [Configuration](../../../showcases/mobility/sumo/basic/omnetpp.ini) |
| A car in the dynamic or roadside showcase | `SumoNodeManager` creates a host from `hostType` when that car first has an active sample. | The new host starts at the sampled pose and is removed when the car arrives. The showcase host configures its own IPv4 address during initialization through `HostAutoConfigurator`. [Dynamic network](../../../showcases/mobility/sumo/dynamic/SumoDynamicVehicles.ned) · [Host type](../../../showcases/mobility/sumo/dynamic/SumoAdhocHost.ned) |
| `background` in `BackgroundTraffic` | SUMO simulates a third car without a corresponding INET host. | Qtenv can show a moving marker. The vehicle has no INET antenna or applications. [Background route](../../../showcases/mobility/sumo/basic/background.rou.xml) · [Configuration](../../../showcases/mobility/sumo/basic/omnetpp.ini) |

A dynamic `hostType` accepts the parameters `vehicleId` and `sumoManagerModule` and contains a `SumoMobility` submodule named `mobility`. The node manager supplies both parameters before building and initializing the host. [Host construction and removal](../../../src/rodas/node/sumo/SumoNodeManager.cc)

## Road geometry, live overlays and buildings

The road file supplies the geometry for the canvas. Live overlay data comes from the current snapshot. Buildings affect packet reception when the scenario loads their converted footprints into the physical environment and configures an obstacle-loss model.

```mermaid
flowchart LR
    Net["SUMO network XML"] -->|"Lane and junction shapes"| Roads["Road network overlay"]
    Net -->|"Controlled movement and linkIndex"| Signals["Traffic light overlay"]
    Snapshot["Live traffic snapshot"] -->|"Controller state strings"| Signals
    Snapshot -->|"Positions of vehicles without a binding"| Vehicles["Vehicle marker overlay"]
    Footprints["SUMO building polygons"] -->|"Offline conversion"| Environment["INET physical environment"]
    Environment -->|"Building cuboids"| ObstacleLoss["Obstacle loss"]
```

- `SumoRoadNetworkCanvasVisualizer` reads the road file through `SumoRoadGeometry` and projects lane centerlines and junction outlines onto the canvas. It runs in the standalone [road viewer](../../../showcases/mobility/sumo/roads/SumoRoadViewer.ned) as well as in live scenarios. [Road visualizer](../../../src/rodas/visualizer/canvas/sumo/SumoRoadNetworkCanvasVisualizer.cc) · [Geometry reader](../../../src/rodas/visualizer/base/sumo/SumoRoadGeometry.cc)
- `SumoTrafficCanvasVisualizer` shows a marker while a vehicle has an active sample and no mobility binding. The canvas refresh removes the marker when the vehicle leaves or gets a binding. With `observePedestrians` and `displayPedestrianMarkers` enabled, it also shows people who have no host. When the node manager creates a host, its icon replaces the marker. [Vehicle visualizer](../../../src/rodas/visualizer/canvas/sumo/traffic/SumoTrafficCanvasVisualizer.cc) · [Signalized crossing](../../../showcases/mobility/sumo/doc/index.rst)
- `SumoTrafficLightCanvasVisualizer` uses each movement's `linkIndex` from the road XML as a zero-based index into the latest controller state string. In the traffic-light showcase, `Gr` colors the arrow from `southIn` to `eastOut` green because it uses index `0`. The two movements from `westIn` share index `1` and both are red. The same mapping applies to controlled pedestrian movements. [Signal visualizer](../../../src/rodas/visualizer/canvas/sumo/traffic/SumoTrafficLightCanvasVisualizer.cc) · [Two-index road network](../../../showcases/mobility/sumo/trafficlights/roads.net.xml)
- A building can affect the radio through `PhysicalEnvironment`. The offline converter turns selected axis-aligned Cartesian rectangles into cuboids with a specified height and material. In the building-shadow showcase, `IdealObstacleLoss` blocks the path when the line between the car's antenna and the roadside antenna intersects the warehouse cuboid. [Building converter](../../../showcases/wireless/sumobuildings/convert-buildings.py) · [Building-shadow configuration](../../../showcases/mobility/sumo/shadowing/omnetpp.ini)

**Hiding signal arrows and collecting signal states are independent settings.** The crossing showcase's `NoSignalOverlay` hides the arrows through `displaySignals = false` and continues collecting states for `crossing`. The traffic-light showcase's configuration of the same name also clears `trafficLightIds`, so the manager stops collecting the states. SUMO runs its traffic-light programs in both cases. [Crossing configuration](../../../showcases/mobility/sumo/crossing/omnetpp.ini) · [Traffic-light configuration](../../../showcases/mobility/sumo/trafficlights/omnetpp.ini)

Start with the [showcase guide](../../../showcases/mobility/sumo/doc/index.rst) for runnable examples and the [SUMO checks](../../../tests/misc/sumo/README.md) for trace comparisons.
