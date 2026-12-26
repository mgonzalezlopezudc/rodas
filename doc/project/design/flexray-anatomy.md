# FlexRay anatomy

Two electronic control units (ECUs) can read the same schedule and disagree
about when a slot starts. Each runs on its own oscillator. During startup the
ECUs learn where their peers place cycle boundaries by observing their frames.

The ECUs that share a FlexRay schedule form a **cluster**. To follow a value
through the cluster, start where the host application writes it into a buffer.
The controller selects the buffer when the assigned slot opens. The physical
layer (PHY) then sends the frame on the selected channel.

For a first run see the [user guide](../../src/users-guide/ch-flexray.rst).
To trace the timing in code, see the
[developer guide](../../src/developers-guide/ch-flexray.rst). The
[standards profile](../evidence/protocol/flexray/standards.md) describes
which digital behavior the model covers.

## From an ECU to the cluster

In the [mixed example](../../../examples/flexray/FlexRayCluster.ned),
all three nodes attach to a shared wire on A and an active star on B.
The diagram shows the inside of `node[0]`. One controller operates both
channels. Dashed arrows show where modules read the configuration and
the local clock. Solid lines carry messages or wire activity.

RODAS supplies the FlexRay modules. INET supplies the clock, dispatchers
and the passive `WireJunction` used for taps along the bus. In the INET
checkout its implementation is in
`src/inet/physicallayer/wired/common/WireJunction.cc`.

```mermaid
flowchart LR
    Config["Shared cluster configuration"]
    subgraph ECU["FlexRayNode"]
        Host["Host application"] <--> Dispatcher["MessageDispatcher"]
        Clock["Local oscillator-based clock"]
        subgraph NIC["FlexRayInterface"]
            Controller["FlexRayController"]
            Controller <--> PhyA["phyA"]
            Controller <--> PhyB["phyB"]
        end
        Dispatcher <--> Controller
        Clock -.-> Controller
        Clock -.-> PhyA
        Clock -.-> PhyB
    end
    Controller -.-> Config
    PhyA <-->|"Channel A"| Bus["Passive bus with WireJunction taps"]
    PhyB <-->|"Channel B"| Star["FlexRayActiveStar"]
```

| Part | What it does |
| --- | --- |
| `FlexRayClusterConfiguration` | Loads and validates the XML schedule. Stores the segment lengths and each node's channels, timing and transmit slots. Its getters supply configuration to the controllers. [Configuration module](../../../src/rodas/linklayer/flexray/FlexRayClusterConfiguration.cc) |
| `FlexRayNode` | Composes a local clock, an optional FlexRay host, an interface table, a message dispatcher, and the FlexRay interface. [Node wiring](../../../src/rodas/node/flexray/FlexRayNode.ned) |
| `FlexRayInterface` | Connects the host side to one controller and instantiates a `FlexRayPhy` for each enabled wire port. Channel A uses controller gate index `0` and B uses `1`. [Interface wiring](../../../src/rodas/linklayer/flexray/FlexRayInterface.ned) |
| `FlexRayController` | Owns the host buffers and the local cycle. Assembles frames, handles slot timing and validation, and implements wakeup, startup, and clock synchronization. [Controller state](../../../src/rodas/linklayer/flexray/FlexRayController.h) |
| `FlexRayPhy` and `FlexRayWire` | The PHY encodes frames, drives symbols, and recognizes activity and decoded frames on one channel. It supplies the transmission duration. The wire channel supplies propagation delay. [PHY](../../../src/rodas/physicallayer/wired/flexray/FlexRayPhy.cc) · [Wire](../../../src/rodas/physicallayer/wired/flexray/FlexRayWire.ned) |
| `WireJunction` or `FlexRayActiveStar` | Passive taps propagate activity along a bus. An active star selects a signal from one branch and forwards it to the other enabled branches after a delay. A sleeping star can recognize wakeup on an enabled branch and start forwarding after its reaction time. If a transmitter stops early, both topologies propagate the new end time. [Bus wiring](../../../examples/flexray/FlexRayCluster.ned) · [Active star](../../../src/rodas/physicallayer/wired/flexray/FlexRayActiveStar.cc) |
| `FlexRayDemoApp` | Generates configured periodic and sporadic streams. Identified payloads let a receiver consolidate redundant copies and accept the latest sequence for a stream. [Demo application](../../../src/rodas/applications/flexray/FlexRayDemoApp.cc) |
| `FlexRayFaultLink` | Inserts a scripted omission or encoded-bit error on a two-port link in a controlled experiment. [Fault link](../../../src/rodas/physicallayer/wired/flexray/FlexRayFaultLink.cc) |
| `FlexRayEventRecorder` | Subscribes to application, controller-buffer and wire observations and writes TSV traces with a JSON manifest for offline analysis. [Event recorder](../../../src/rodas/applications/flexray/measurement/FlexRayEventRecorder.ned) |

## One communication cycle

In the [example cluster](../../../examples/flexray/README.md), each
communication cycle lasts a nominal 5 ms. The controller measures the
schedule in **macroticks** of nominally 1 µs. A transmission can start
at the **action point**, four macroticks after the start of the assigned
slot or minislot. The [timing notes](../evidence/model/flexray/notes.md)
explain how local oscillator time maps to the schedule.

```mermaid
flowchart LR
    Static["Static segment<br/>85 slots × 35 µs"]
    Dynamic["Dynamic segment<br/>219 minislots × 9 µs"]
    Symbols["Symbol window<br/>40 µs"]
    Idle["Network idle time<br/>14 µs"]
    Static --> Dynamic --> Symbols --> Idle
    Idle --> Next["Next cycle"]
```

- **Static segment.** The controller advances through fixed-length slots at the same local boundaries on A and B. It assembles a frame at slot start and starts transmission at the action point. A scheduled static buffer with no valid payload produces a null frame, which can still carry sync and startup flags. [Static slot behavior](../../../tests/protocol/flexray/static-communication.md)
- **Dynamic segment.** The controller tracks a slot ID and a minislot position separately for each channel. On a quiet channel, an empty slot takes one minislot. Activity can occupy several minislots before the next slot ID starts. A pending dynamic payload can transmit when its slot arrives within the configured transmit limits. [Dynamic slot behavior](../../../tests/protocol/flexray/dynamic-communication.md)
- **Symbol window and network idle time.** The running model advances through the configured symbol window and uses the start of network idle time to calculate clock-correction terms. Wakeup and startup symbols follow their own procedures. [Cycle boundary handling](../../../src/rodas/linklayer/flexray/FlexRayController.cc) · [Clock correction](../../../src/rodas/linklayer/flexray/FlexRayControllerSync.cc)

### The same dynamic slot can start earlier on B

In the [scheduling showcase](../../../showcases/flexray/scheduling/doc/index.rst),
ECU 1 has a transmit buffer for slot 87 on each channel. When slot 86
is empty on both channels, the slot 87 copies start together. ECU 0 can
also use slot 86 on A, as in the [mixed schedule](../../../examples/flexray/mixed.xml).
That transfer takes several minislots. The table shows the effect on
cycle 8, measured relative to ECU 0's cycle start.

| Slot 86 on A | Slot 87 starts on A | Slot 87 starts on B | Slot 87 reaches ECU 2 on A |
|---|---:|---:|---:|
| Empty | 2,988.142 µs | 2,988.142 µs | 3,020.120 µs |
| Occupied | 3,015.139 µs | 2,988.142 µs | 3,047.120 µs |

Only A moved. The extra traffic delayed its copy by about 27 µs. Static
slot 3 still started at 74.007 µs in both runs.

## Follow a static payload

Suppose a host writes two bytes for static slot 3 on channel A. The
[`FlexRayReq` tag](../../../src/rodas/linklayer/flexray/FlexRayReq.msg)
names a buffer by slot, channel, cycle repetition and cycle offset.
The last two fields select the cycles in which it may transmit.

At the slot boundary the [controller](../../../src/rodas/linklayer/flexray/FlexRayController.cc)
copies the current value and pads it to 16 bytes. It builds a frame with
a five-byte header, the padded payload and a three-byte trailer. It
copies the configured header checksum (CRC) and computes the frame CRC
for the transmitting channel. The [frame codec](../../../src/rodas/linklayer/flexray/FlexRayFrameSerializer.cc)
and PHY turn the assembled frame into an encoded transmission.
The request tag stays on the host side.

```mermaid
sequenceDiagram
    participant H as Sending host
    participant T as Sending controller
    participant P as Sending PHY A
    participant R as Receiving PHY A
    participant C as Receiving controller
    participant D as Receiving host
    H->>T: Payload with FlexRayReq for slot 3 on A
    Note over T: At slot start, assemble the frame
    T->>P: At the action point, send a frame command
    P->>R: Propagate encoded activity on channel A
    R->>C: Report the decoded frame
    Note over C: Check CRCs and the local slot and cycle
    C->>D: At slot end, deliver payload with FlexRayInd
```

The receiving PHY checks the coding and reconstructs the bytes. Its
[controller](../../../src/rodas/linklayer/flexray/FlexRayController.cc)
checks the CRCs, slot and cycle. In normal active or normal passive
operation, the controller delivers each accepted frame containing data
at slot end. The application receives the padded payload and a
`FlexRayInd` tag identifying the channel, slot and cycle.

With two channels a host may receive two indications for one update.
[Dual-channel delivery](../../../tests/protocol/flexray/FlexRayStaticDualChannel.test)
exercises that path. The [workload showcase](../../../showcases/flexray/workloads/doc/index.rst)
shows how the receiving application can use sequence numbers to
suppress duplicate values.

### Packet and wire classes

The diagram shows three different uses of an INET `Packet`. The host
write carries `FlexRayReq`, the assembled frame contains
[`FlexRayHeader` and `FlexRayTrailer`](../../../src/rodas/linklayer/flexray/FlexRayHeader.msg),
and the delivered payload carries `FlexRayInd`. The
[transmitting PHY](../../../src/rodas/physicallayer/wired/flexray/FlexRayPhy.cc)
wraps the assembled packet in a
[`FlexRayWireSignal`](../../../src/rodas/physicallayer/wired/flexray/FlexRayWireSignal.h)
and attaches the encoded bits. A signal that only drives the line low
carries no frame packet.

```mermaid
classDiagram
    direction LR
    class FlexRayWireSignal {
        bits
        encodingDuration
    }
    class FlexRayReq {
        slotId
        channel
        cycleRepetition
        cycleOffset
    }
    class FlexRayHeader {
        frameId
        cycleCount
        payloadWords
        headerCrc
    }
    class FlexRayTrailer {
        frameCrc
    }
    class FlexRayInd {
        slotId
        channel
        cycleCount
    }
    FlexRayWireSignal *-- "0..1" Packet : encapsulates
    Packet o-- "0..1" FlexRayReq : write tag
    Packet o-- "0..1" FlexRayHeader : header chunk
    Packet o-- "0..1" FlexRayTrailer : trailer chunk
    Packet o-- "0..1" FlexRayInd : delivery tag
```

The [model architecture](flexray-model-architecture.md) explains who owns the buffer snapshot, how a node starts its schedule, and how receive observations affect clock correction. The [release verification](../evidence/protocol/flexray/verification.md) links to the executed checks for the digital model. The [showcases](../../../showcases/flexray/index.rst) cover wakeup, startup, synchronization, scheduling, dependability and application workloads in complete clusters.
