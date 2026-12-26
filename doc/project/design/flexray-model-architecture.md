# FlexRay model architecture

How can slot 87 start earlier on channel B than on A if both use the same
clock? In the mixed example, slot 86 carries a frame on A. The extra time it
takes delays the next dynamic slot on A alone.

Each electronic control unit (ECU) has one local FlexRay controller and a
separate physical layer (PHY) for each enabled channel. The controller uses
eligible synchronization frames from both channels to correct the shared local
clock schedule.

The [user guide](../../src/users-guide/ch-flexray.rst) introduces the
cycle and cluster configuration. The [module reference](flexray-anatomy.md)
follows a frame through the node. The
[developer guide](../../src/developers-guide/ch-flexray.rst) identifies
the relevant source files and measurement points.

## Who owns the state?

| State | Owner and lifetime |
| --- | --- |
| Cycle timing and transmit assignments | `FlexRayClusterConfiguration` parses and validates the XML during local initialization. Controllers read the cycle and their own node's settings at link-layer startup. The configuration is read-only during operation. [Cluster configuration](../../../src/rodas/linklayer/flexray/FlexRayClusterConfiguration.cc) |
| Host payloads and in-progress slots | The controller owns the configured buffers, their validity and versions, and the frame selected for each channel's open slot. A write updates a buffer. Slot assembly captures its current value. [Controller data path](../../../src/rodas/linklayer/flexray/FlexRayController.cc) |
| Controller state and cycle timing | The controller owns wakeup, startup, normal operation, and halt state, as well as the local cycle start time, cycle number and clock corrections. It uses one cycle-boundary timer and one dynamic timer per channel. `FlexRayClockCorrection` is a helper owned by the controller, with measurements scoped to an even/odd cycle pair. [Controller state](../../../src/rodas/linklayer/flexray/FlexRayController.h) · [Clock measurement helper](../../../src/rodas/linklayer/flexray/FlexRayClockCorrection.cc) |
| Oscillator time and wire activity | Each ECU's clock supplies local time to the controller and its PHYs. Each PHY owns its actual driver state, current transmission, remote-wakeup detection and in-flight receptions. A junction or star tracks which outgoing transmissions came from each input. [PHY](../../../src/rodas/physicallayer/wired/flexray/FlexRayPhy.cc) · [Active star](../../../src/rodas/physicallayer/wired/flexray/FlexRayActiveStar.cc) · [INET junction in the example network](../../../examples/flexray/FlexRayCluster.ned) |
| Application stream state | The demo application owns release timers, stream identities and each receiver's latest accepted sequence. The controller still owns the transmit buffer versions and selects a snapshot at slot assembly. [Application](../../../src/rodas/applications/flexray/FlexRayDemoApp.cc) · [Controller](../../../src/rodas/linklayer/flexray/FlexRayController.cc) |
| Scripted connectivity and corruption | A star rejects branch changes during forwarding. A fault link tracks whether it is enabled and which bit to corrupt next. If an ongoing transmission ends early, the link still passes on the new end time. [Star](../../../src/rodas/physicallayer/wired/flexray/FlexRayActiveStar.cc) · [Fault link](../../../src/rodas/physicallayer/wired/flexray/FlexRayFaultLink.cc) |

The passive `WireJunction` comes from INET. In that checkout, see
`src/inet/physicallayer/wired/common/WireJunction.cc`. The active star,
controller and PHY are part of RODAS.

### Controller and PHY classes

Filled diamonds show state owned by a component. Solid arrows show references, and dashed lines show connections that carry messages through NED gates. The controller has two `Slot` records indexed by channel, even in a single-channel ECU. A slot can reference the `TransmitBuffer` it selected when it assembled the frame. The PHY and the active star use the same wakeup detector class. The PHY owns one detector, and a star configured to start asleep allocates one per branch. [Controller class](../../../src/rodas/linklayer/flexray/FlexRayController.h) · [PHY class](../../../src/rodas/physicallayer/wired/flexray/FlexRayPhy.h) · [Active-star class](../../../src/rodas/physicallayer/wired/flexray/FlexRayActiveStar.h) · [Active-star initialization](../../../src/rodas/physicallayer/wired/flexray/FlexRayActiveStar.cc)

```mermaid
classDiagram
    direction TB
    class FlexRayController
    class FlexRayPhy
    class FlexRayClusterConfiguration
    class FlexRayClockCorrection
    class IClock {
        <<interface>>
    }
    class Slot {
        version
        frameSent
    }
    class TransmitBuffer {
        payload
        version
        valid
    }
    IClock <-- FlexRayController : schedules boundaries
    IClock <-- FlexRayPhy : times bits
    FlexRayClusterConfiguration <-- FlexRayController : reads schedule
    FlexRayController *-- FlexRayClockCorrection : correction
    FlexRayController *-- "2" Slot : slots
    FlexRayController *-- "0..*" TransmitBuffer : buffers
    Slot --> "0..1" TransmitBuffer : selected
    FlexRayController .. FlexRayPhy : commands and events
    FlexRayPhy .. FlexRayActiveStar : star wiring
    FlexRayPhy .. WireJunction : passive bus wiring
    FlexRayPhy *-- FlexRayWakeupDetector : channel detector
    FlexRayActiveStar *-- "0..*" FlexRayWakeupDetector : branch detectors
```

The shared configuration checks for conflicts before any ECU runs. It allows one transmit assignment per channel, slot, and eligible cycle. A startup/sync key slot has one owner cluster-wide, with an assignment in every cycle on each of that owner's attached channels. Each controller also checks that its configured channels match its PHY ports. Runtime slot decisions come from each controller's timers and PHY observations. [Schedule validation](../../../src/rodas/linklayer/flexray/FlexRayClusterConfiguration.cc) · [Controller startup checks](../../../src/rodas/linklayer/flexray/FlexRayController.cc)

The controller cancels its schedule, startup, and wakeup timers on stop or crash, discards pending payloads and open slots, and returns to `CONFIG`. Each PHY shortens an in-progress transmission and clears its reception and timer state. Startup restores the configured driver state and the host drives a new `RUN` sequence. [Controller lifecycle](../../../src/rodas/linklayer/flexray/FlexRayController.cc) · [PHY lifecycle](../../../src/rodas/physicallayer/wired/flexray/FlexRayPhy.cc) · [Lifecycle fixture](../../../tests/protocol/flexray/FlexRayTtdLifecycle.test)

## What crosses each boundary?

| Boundary | Contract |
| --- | --- |
| Host ↔ controller | The dispatcher routes the FlexRay service. Packet tags `FlexRayReq` and `FlexRayInd` identify buffer writes and received data. Tagged messages carry `FlexRayCommandReq` and `FlexRayStatusInd` for controller commands and wakeup status. [Data tags](../../../src/rodas/linklayer/flexray/FlexRayReq.msg) · [Command and status tags](../../../src/rodas/linklayer/flexray/FlexRayCommandReq.msg) |
| Controller ↔ PHY | `FlexRayPhyCommand` carries a frame or directs an operation such as driving low, enabling the driver, or aborting. `FlexRayPhyEvent` reports observations such as activity, a receive timestamp, a decoded frame, idle, or transmit progress. The gate index identifies the channel. [PHY command and event types](../../../src/rodas/physicallayer/wired/flexray/FlexRayWireSignal.h) |
| PHY ↔ medium ↔ PHY | `FlexRayWireSignal` carries encoded bits or a driven-low interval. Each link has its own transmission identity. Media components propagate encoded activity and map shortening updates to the affected outgoing transmissions. A PHY turns the received signal into observations for its controller. [Wire signal](../../../src/rodas/physicallayer/wired/flexray/FlexRayWireSignal.h) · [Active star](../../../src/rodas/physicallayer/wired/flexray/FlexRayActiveStar.cc) · [INET junction in the example network](../../../examples/flexray/FlexRayCluster.ned) |

### Which value does a single-shot buffer send?

In single-shot mode the controller should clear a payload once it has
sent it. A new write during the slot creates a subtle case. The
[slot 2 example](../../../tests/protocol/flexray/FlexRayStaticSingleShot.test)
illustrates why the controller tracks a version for each buffer.

```mermaid
sequenceDiagram
    participant H as Host
    participant B as Transmit buffer
    participant C as Controller
    participant P as PHY
    H->>B: Write 01 02
    B->>C: 45 µs · copy 01 02 at slot start
    H->>B: 47 µs · replace with 03 04
    C->>P: 49 µs · transmit the saved 01 02
    P-->>C: FRAME_SENT
    Note over B,C: The buffer has changed. Keep 03 04 for cycle 1.
```

At slot end the [controller](../../../src/rodas/linklayer/flexray/FlexRayController.cc)
clears a single-shot buffer only if the PHY reported `FRAME_SENT` and
the buffer still has the version used to assemble that frame. In this
example, cycle 1 sends the replacement and clears it. Cycle 2 carries a
static null frame.

### What happens at a dynamic slot boundary?

The [dynamic scheduler](../../../src/rodas/linklayer/flexray/FlexRayControllerDynamic.cc)
uses activity on each channel to decide when its next slot starts. The
controller checks the latest permitted transmit minislot and leaves room
for the dynamic idle phase. If the dynamic trailing sequence would start
too late, the controller stops transmission at the cutoff. The PHY
reports the new end time to the medium.

If the cutoff precedes the [PHY's frame-sent milestone](../../../src/rodas/physicallayer/wired/flexray/FlexRayPhy.cc)
at the start of the frame end sequence, the single-shot payload remains
pending. At a shared timestamp, the controller processes wire and PHY
observations before its boundary timer. A frame that finishes decoding
exactly at a slot boundary can therefore still be accepted. See the
[timing conventions](../evidence/model/flexray/notes.md).

## How an ECU starts its schedule

**Wakeup** prepares the drivers. **Startup** establishes a common
schedule. A sleeping receiver reports a recognized wakeup pattern to
the controller, which passes it to the host. The host can then issue
`ENABLE_DRIVER` for that channel.

The [initiating controller](../../../src/rodas/linklayer/flexray/FlexRayControllerWakeup.cc)
listens first. It can finish wakeup when it recognizes traffic or send
a wakeup pattern on the selected channel. It returns to `READY` with
the result. The [demo host](../../../src/rodas/applications/flexray/FlexRayDemoApp.cc)
coordinates the requested wakeups before issuing `RUN`.

An ECU can integrate and exchange frames on one enabled channel while its other driver sleeps. Assembly skips the sleeping channel and preserves its pending payloads. An enabled driver can transmit from its buffers when the next eligible slots open. A node permitted to initiate startup is a **coldstarter**. A coldstarter with an expired noise timer needs an idle attached channel before beginning an attempt. [Frame assembly](../../../src/rodas/linklayer/flexray/FlexRayController.cc) · [Startup timer](../../../src/rodas/linklayer/flexray/FlexRayControllerStartup.cc)

The diagram follows successful startup paths after `RUN`. An eligible coldstarter may still integrate from startup traffic it hears while listening.

```mermaid
flowchart TD
    Ready["READY with an enabled driver"] -->|"Host sends RUN"| Listen["Listen for startup activity"]
    Listen -->|"Permitted coldstarter and listen conditions met"| Lead["Send CAS and start a local cycle"]
    Lead --> Key["Transmit startup and sync frames in the key slot"]
    Listen -->|"Receive a candidate startup frame"| Pair["Use an even/odd startup frame pair to initialize the local schedule"]
    Pair --> Follow["Check consistency and join according to node role"]
    Key -->|"Peer startup traffic confirms timing"| Active["NORMAL_ACTIVE"]
    Follow -->|"Required startup identities and timing agree"| Active
```

With distributed time-triggered synchronization (TT-D), each controller
builds its schedule from received traffic. A coldstarter can send a
collision avoidance symbol (CAS) on its awake, idle channels and begin a
local schedule. It sends startup and synchronization frames in its
reserved key slot.

A joining controller looks for a pair of startup frames on one channel
in an even cycle and the following odd cycle. It can estimate the cycle
timing before finishing the second frame. Once it validates that frame,
it checks whether enough distinct startup identifiers agree. Copies of
the same key-slot frame on A and B count once. An aborted startup
discards the tentative schedule and returns the controller to listening.
See the [startup controller](../../../src/rodas/linklayer/flexray/FlexRayControllerStartup.cc)
and the [startup checks](../../../tests/protocol/flexray/ttd-startup.md).

## How a running ECU keeps time

The model has two timing scales. The constant-drift oscillator supplies nominal 25 ns microticks. The PHY uses four microticks per bit for the nominal 10 Mbit/s line rate. The controller builds its nominal 1 µs macroticks from that same local clock. Rate and offset correction change where the controller places its MAC boundaries in oscillator time. The PHY continues to derive bit duration from the oscillator. [Clock and controller setup](../../../src/rodas/linklayer/flexray/FlexRayController.cc) · [PHY timing](../../../src/rodas/physicallayer/wired/flexray/FlexRayPhy.cc) · [Model timing](../evidence/model/flexray/notes.md)

```mermaid
flowchart TD
    PHY["PHY timestamps the receive reference in local clock time"]
    Slot["Controller checks the frame and selects eligible sync samples"]
    Deviation["Compare measured and expected timing, accounting for delays"]
    Corrections["At network idle start, compute offset and, in odd cycles, rate"]
    Offset["Apply offset over the correction interval at the end of the odd cycle"]
    Rate["Apply the new rate from the next even cycle"]
    PHY --> Slot --> Deviation --> Corrections
    Corrections --> Offset
    Corrections --> Rate
```

After a static slot, the controller compares the receive timestamp of
an eligible synchronization frame with the expected transmission time,
allowing for decoding and propagation delays. It uses two corrections.

* **Offset** adjusts the position of the schedule. It uses this cycle's
  samples. If the same identifier arrives on both channels, the
  controller uses the smaller deviation.
* **Rate** adjusts the pace of the schedule. It compares even and odd
  samples for the same identifier on the same channel. If both channels
  supply a pair, the controller averages the differences.

A correction outside the configured limits can change the state at cycle
end. The controller also counts consecutive cycle pairs with missing
corrections. Depending on the error and policy, it can enter
`NORMAL_PASSIVE`, where reception continues, or `HALT`. See the
[synchronization path](../../../src/rodas/linklayer/flexray/FlexRayControllerSync.cc)
and [correction calculations](../../../src/rodas/linklayer/flexray/FlexRayClockCorrection.cc).

**Example. Delivery and clock correction have separate checks.** In the cross-channel content-error fixture, A carries a valid non-null sync frame and B carries an otherwise valid frame with the wrong cycle count in the same slot. The receiver delivers the payload from A. It excludes A's timing sample because B reported a content error for the slot. The next cycle repeats the A frame with B silent, and that A frame contributes a timing sample. [Cross-channel content-error fixture](../../../tests/protocol/flexray/FlexRaySyncCrossChannelContentError.test)

In normal passive state, the controller keeps measuring incoming synchronization frames. Its configured recovery threshold requires consecutive valid correction pairs and enough remote startup identities observed on the same channel in both cycles. A missing term or an out-of-bounds correction resets recovery progress. [Passive recovery fixture](../../../tests/protocol/flexray/normal-passive-recovery.md) · [Synchronization state transitions](../../../src/rodas/linklayer/flexray/FlexRayControllerSync.cc)

The [dependability showcase](../../../showcases/flexray/dependability/doc/index.rst)
illustrates why these states matter. After a 20 ms isolation the receiver
accepted data 0.113 ms after reconnection. Its controller returned to
`NORMAL_ACTIVE` only after 10.008 ms. The application and controller
therefore report different recovery times.

## Where to observe the behavior

`cycleStarted` and `controllerState` report the controller's cycle and operating state. `dynamicSlotA` and `dynamicSlotB` report its channel-local slot IDs. `frameTransmissionStarted` is emitted at the transmitting PHY, while `receivedOnA` and `receivedOnB` are emitted by the demo host on delivery. For a timing comparison across ECUs, use the same cycle count and identify the observation point before comparing timestamps. [Controller signals](../../../src/rodas/linklayer/flexray/FlexRayController.ned) · [PHY signals](../../../src/rodas/physicallayer/wired/flexray/FlexRayPhy.ned) · [Example measurements](../evidence/model/flexray/results.md)

The verified profile covers nominal 10 Mbit/s digital activity and propagation, distributed TT-D timing, and passive buses or an active star per channel. Its fixtures observe controller state, wire events and host delivery. Electrical waveforms, transceiver pins and cascaded stars are outside this model profile. [Standards profile](../evidence/protocol/flexray/standards.md) · [Release verification](../evidence/protocol/flexray/verification.md)

The optional recorder subscribes to synchronous `FlexRayApplicationEvent` and `FlexRayBufferEvent` payloads and to wire-reception signals. It writes release, acceptance, buffer-version and wire-interval records for offline analysis. The event objects remain owned by their emitters for the duration of signal delivery. [Application event](../../../src/rodas/applications/flexray/FlexRayApplicationEvent.h) · [Buffer event](../../../src/rodas/linklayer/flexray/FlexRayBufferEvent.h) · [Recorder](../../../src/rodas/applications/flexray/measurement/FlexRayEventRecorder.cc)
