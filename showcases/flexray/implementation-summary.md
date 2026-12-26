# FlexRay in RODAS

The sender writes 50 updates. The receiver gets ten. Each of those ten arrives
in just 0.036 ms on average. Where did the other 40 go?

In the workload study the sender writes every millisecond, but its FlexRay
slot comes around once every 5 ms. A newer value can replace an older one in
the buffer before it ever reaches the wire.

FlexRay gives electronic control units (ECUs) a repeating schedule for
exchanging data. Each ECU runs the schedule on its own oscillator and uses
frames from other ECUs to keep time. A **static slot** reserves a fixed
transmission opportunity every cycle. In the **dynamic segment**, an earlier
transmission can delay later slots on the same channel.

The [example networks](../../examples/flexray/README.md) show how the
controllers start and agree on the time. The [showcases](index.rst)
measure what changes when a clock drifts, a link fails or a sample arrives
too late for its slot.

The model covers distributed time-triggered synchronization (TT-D),
wakeup, startup and digital signaling at a nominal 10 Mbit/s. The
[FlexRay v3.0.1 profile](../../doc/project/evidence/protocol/flexray/standards.md)
excludes electrical waveforms, cascaded stars and wakeup during normal
operation.

## Architecture

A [FlexRayNode](../../src/rodas/node/flexray/FlexRayNode.ned) contains
an optional host application, a message dispatcher, an interface table
and an oscillator-based clock. Its [FlexRayInterface](../../src/rodas/linklayer/flexray/FlexRayInterface.ned)
has one controller and a separate physical layer (PHY) for each enabled
channel. Every controller reads the same XML schedule at initialization.
It provides cycle and slot lengths, channel assignments and transmit
buffers. Each controller then runs independently.

The diagram shows one of three ECUs in the mixed cluster. Channel A uses
a shared wire, or passive bus. On channel B an active star receives each
signal on one branch and forwards it to the other enabled branches.
[Architecture reference](../../doc/project/design/flexray-model-architecture.md)

```mermaid
flowchart LR
    Config["Cluster XML schedule"]
    subgraph ECU["One FlexRayNode"]
        Host["Host"] <--> Dispatch["Message dispatcher"]
        Dispatch <--> Controller["FlexRayController"]
        Clock["Local oscillator clock"] -.-> Controller
        Clock -.-> A["PHY A"]
        Clock -.-> B["PHY B"]
        Controller <--> A
        Controller <--> B
    end
    Config -.-> Controller
    A <-->|"A"| Bus["Passive bus and WireJunction taps"]
    B <-->|"B"| Star["Active star"]
```

### Class diagram

The controller owns the local cycle, host buffers, slot snapshots, and clock correction. The PHY owns the driver, wire activity, and in-flight receptions for one channel. It times encoded bits using the same oscillator that the controller uses to schedule MAC boundaries. The star selects ingress signals and forwards them to its other enabled branches. The diagram shows C++ relationships at those boundaries. Diamonds mark owned state, arrows mark references, and dashed lines mark message paths. [Controller header](../../src/rodas/linklayer/flexray/FlexRayController.h) · [PHY header](../../src/rodas/physicallayer/wired/flexray/FlexRayPhy.h) · [Star header](../../src/rodas/physicallayer/wired/flexray/FlexRayActiveStar.h)

```mermaid
classDiagram
    direction TB
    class Slot {
        version
        frameSent
    }
    class TransmitBuffer {
        payload
        version
        valid
    }
    FlexRayController --> FlexRayClusterConfiguration : reads schedule
    FlexRayController *-- FlexRayClockCorrection
    FlexRayController *-- "2" Slot
    FlexRayController *-- "0..*" TransmitBuffer
    Slot --> "0..1" TransmitBuffer : selected buffer
    FlexRayController .. FlexRayPhy : commands and observations
    FlexRayPhy *-- FlexRayWakeupDetector
    FlexRayActiveStar *-- "0..*" FlexRayWakeupDetector : branch detectors
    FlexRayPhy .. FlexRayActiveStar : star connection
    FlexRayPhy .. WireJunction : passive connection
```

## From wakeup to a delivered payload

1. **Wake the line.** The initiating host selects a channel and requests wakeup. The controller listens and can emit a wakeup pattern. A sleeping PHY reports remote wakeup so its host can enable that driver. A sleeping active star first detects the pattern and wakes, then forwards the remaining activity. In the mixed example the host wakes B, waits for `READY`, and selects A for the second wakeup. [Wakeup control](../../src/rodas/linklayer/flexray/FlexRayControllerWakeup.cc) · [Demo host](../../src/rodas/applications/flexray/FlexRayDemoApp.cc)
2. **Establish the schedule.** After the host issues `RUN`, a node allowed to initiate startup (a coldstarter) that finds an idle channel can send a collision avoidance symbol (CAS) and start a local cycle. It sends startup and synchronization frames in its reserved key slot. A joining ECU uses startup frames from consecutive even and odd cycles to initialize timing and checks the required startup identities before joining. Redundant copies of one key-slot frame count as one identity. [Startup control](../../src/rodas/linklayer/flexray/FlexRayControllerStartup.cc)
3. **Send and receive in slots.** A host writes a payload with a `FlexRayReq` tag identifying its configured buffer. At slot start the controller copies the current buffer contents. It starts transmission at the scheduled instant inside that slot, called the action point. It assembles a five-byte header, the payload and any padding, and a three-byte CRC trailer. The PHY encodes the frame and sends a `FlexRayWireSignal`. The receiving PHY decodes it and reports it to its controller. After slot and frame validation, the receiving controller delivers a non-null payload with `FlexRayInd` identifying the observed slot, cycle, and channel. A dual-channel frame can yield one indication per channel. [Frame path](../../doc/project/design/flexray-anatomy.md#follow-a-static-payload)
4. **Keep the clocks aligned.** The controller compares eligible sync-frame receive timestamps with its own expected action points after compensating for delays. At network idle start it computes offset and, in odd cycles, rate corrections. The offset is applied near the end of the odd cycle, and the new rate is used from the next even cycle. These corrections move the slot boundaries. The oscillator continues to determine PHY bit timing. [Clock correction](../../src/rodas/linklayer/flexray/FlexRayControllerSync.cc)

```mermaid
%%{init: {"sequence": {"actorMargin": 25, "width": 120, "mirrorActors": false}}}%%
sequenceDiagram
    participant H as Sending host
    participant C as Sending controller
    participant P as Sending PHY A
    participant R as Receiving PHY A
    participant D as Receiving controller
    participant E as Receiving host
    H->>C: Write slot 3 on A
    Note over C: At slot start,<br/>snapshot and pad to 16 B
    C->>P: Send at action point
    P->>R: Encoded activity on A
    R->>D: Report decoded frame
    D->>E: Deliver FlexRayInd<br/>at slot end
```

### Reading the schedule

In the example cluster a nominal 5 ms cycle has **85 static slots × 35 µs**, then **219 dynamic minislots × 9 µs**, a **40 µs symbol window**, and **14 µs of network idle time**. Both action points are four nominal 1 µs macroticks into the slot or minislot. The example uses key slots 1 and 2 for startup and synchronization, and slot 3 for the periodic two-byte host value. The static slot can send a null frame when its buffer has no valid data. [Example schedule](../../examples/flexray/README.md)

The dynamic scheduler tracks slot ID and minislot position independently on A and B. An empty slot takes one minislot. Occupying slot 86 on A uses additional minislots on A, so ECU 1 reaches its A and B slot 87 buffers at different times in the same cycle. The controller also enforces a transmit cutoff so an overlong transmission can be shortened before it overruns its allowed window. [Dynamic controller](../../src/rodas/linklayer/flexray/FlexRayControllerDynamic.cc)

## Runnable examples and showcases

In all three [example configurations](../../examples/flexray/README.md),
two ECUs can initiate startup and the third joins them. Run 0 lasted
240 ms in each case. All three ECUs were active about 50.046 ms after
ECU 0 issued `RUN`. For a graphical view, [build RODAS](../../README.md#build-on-linux),
run `source setenv` at the repository root, then run
`rodas --release -u Qtenv -c MixedDualChannel -r 0` from `examples/flexray`.

| Example | Medium and traffic |
| --- | --- |
| `PassiveBus` | Channel A connects three taps on a linear bus. The initiating ECU wakes A. |
| `ActiveStar` | Channel A uses a sleeping active star. Peer drivers wake after the star starts forwarding. |
| `MixedDualChannel` | A uses the bus and B uses the star. The host wakes B, then A. Slot 86 carries traffic on A, and slot 87 carries traffic on both channels. |

The [showcases](index.rst) cover 31 configurations in six directories.
The measurements below use one release run per configuration, run 0 and
seed set 0, with OMNeT++ 6.5.0 and INET 4.8.0. Each comparison states
the relevant observation window. The [analyzer](analyze.py) selects
the results and plots seven figures.

The original ten wakeup, startup, clock and scheduling configurations
were also measured in a debug build with INET `6eb3fecf0d` and OMNeT++
`6.4.0aipre2`. The current release runs reproduce the timings quoted
below to the precision shown.

### Wakeup through a passive bus or star

In the 24 ms `PassiveWakeup`, `StarWakeup`, and `SequentialWakeup` runs, the time from the sender entering wakeup send to peer detection is about **34 µs** on the bus and **154 µs** through the sleeping star. The sequential run shows that same behavior on B, then A. Host `RUN` is scheduled beyond the observation window. [Wakeup showcase](wakeup/doc/index.rst)

![Peer wakeup and sender completion relative to wakeup transmission](wakeup/doc/media/wakeup.png)

### Startup and late integration

In `ClusterStartup`, the leading and following coldstarters enter normal active at **52.045 ms** and **57.045 ms**, and ECU 2 joins at **62.046 ms**. Moving ECU 2's `RUN` to 100 ms in `LateIntegration` moves its normal-active transition to **132.052 ms**. With the second coldstarter held back in `SingleColdstarter`, four attempts occur and none of the ECUs reaches normal active within the **140 ms** run. [Startup showcase](startup/doc/index.rst)

![RUN commands, normal-active transitions, first slot 3 delivery, and coldstart attempts](startup/doc/media/startup.png)

### Clock alignment with oscillator drift

For each cycle count from 24 through 39, take the latest minus the earliest recorded cycle start among the three controllers. In the 240 ms `NominalClocks` run the spread is **0.025 µs**. With −100, +100, and 0 ppm oscillators in `OscillatorDrift`, it ranges from **0.136 to 0.237 µs**. Both configurations use clock correction. [Synchronization showcase](synchronization/doc/index.rst)

![Cycle-start spread for nominal and drifting oscillators](synchronization/doc/media/synchronization.png)

The second comparison uses `ScenarioManager` to increase ECU 0's oscillator
frequency by 100 ppm at 107.034 ms. Both the sustained and temporary steps
raise the peak spread to **1.026 µs**. Compare the final rate correction.
It is eight local clock ticks for `FrequencyStep` and zero for
`TemporaryFrequencyStep`, which restores the oscillator at 127.034 ms.

![Clock corrections for permanent and temporary drift](synchronization/doc/media/synchronization-steps.png)

### Dynamic scheduling on A and B

In the 100 ms `EarlierSlotEmpty` and `EarlierSlotOccupied` runs, use ECU 0's cycle 8 start as the time origin. The left panel shows static slot 3 starting **74.007 µs** into the cycle in both cases. The right panel follows slot 87 from transmission start at ECU 1 to delivery at ECU 2. Occupying slot 86 delays slot 87 on A by **26.997 µs** at transmission and **27.000 µs** at delivery. Both timestamps on B stay fixed. [Scheduling showcase](scheduling/doc/index.rst)

![Static slot 3 and dynamic slot 87 timing when slot 86 on A is empty or occupied](scheduling/doc/media/scheduling.png)

### When redundant channels help

In the [dependability study](dependability/doc/index.rst), ECU 0 sends
each sample over two independent stars. `FlexRayFaultLink` can interrupt a
path or corrupt a copy. The receiving `FlexRayDemoApp` accepts each new
sequence once. Compare its acceptance times with the state of ECU 2's
controller.

All 27 samples generated from 100 ms up to 235 ms met their 5 ms deadline
with one path interrupted or one copy corrupted. When both paths were
interrupted for 20 ms, four samples missed their deadlines. The first
post-fault sample reached the application **0.113 ms** after reconnection,
while normal active operation resumed **10.008 ms** after reconnection.
The controller can still receive in its passive state. With both paths
down for 50 ms it halted, and all 27 samples missed their deadlines.

![Controller state and delivery under six fault conditions](dependability/doc/media/dependability.png)

### How the sender's timing affects freshness

The [workload study](workloads/doc/index.rst) records application, buffer
and wire events separately with `FlexRayEventRecorder`. During cycles
20–29 (100.138 ms up to 150.138 ms), moving a release from 1 µs before
slot assembly to 2 µs after it raised mean delivery latency from
**0.036 to 5.033 ms**. The late write waited almost one cycle.

A sender writing every millisecond replaced 40 of 50 updates before
transmission. The ten delivered samples still had a mean latency of
0.036 ms. Check delivery counts and **age of information**, the elapsed
time since generation of the latest accepted value. When channel A failed
for four cycles, sending on A alone delivered six of ten updates and
increased mean age to 7.536 ms. Duplicating the traffic on B delivered
all ten and kept mean age at 2.536 ms.

![Application and wire measurements across twelve workloads](workloads/doc/media/workloads.png)

## Qtenv captures

**Mixed topology and a dynamic frame.** Run `EarlierSlotOccupied` from `showcases/flexray/scheduling` and use **Simulate → Run Until** with `76.095ms`. The blue passive bus runs below the ECUs, and the green branches converge at `starB`. The message log highlights the A copy forwarded from `tap[2]` to ECU 2. Opening `encapsulatedPacket → data → FlexRayHeader` shows frame ID **87**, cycle **8**, and **one payload word**. This view observes a wire transmission. The host delivery in the scheduling chart comes from the receiver's `receivedOnA` vector.

![Qtenv mixed-channel topology with the slot 87 frame and its header open](implementation-summary/qtenv-mixed-slot87.png)

**A joining ECU in normal operation.** Run `ClusterStartup` from `showcases/flexray/startup`, use **Run Until** with `62.152ms`, and select `node[2].flexray.controller` in the object tree. The watched values show `NORMAL_ACTIVE`, cycle 8, and static slot 4, just after the host's first slot 3 reception. The startup chart uses that host event and the recorded `controllerState` transition.

![Qtenv passive-bus cluster showing the third ECU's controller state after integration](implementation-summary/qtenv-startup-controller.png)

## Reproduce the charts

Run the following Bash commands at the RODAS root after building the release
library. The [analyzer](analyze.py) reads OMNeT++ vectors through
`omnetpp.scave.results`. The last two studies also produce event files
for identifying application samples. Keep each study in its own directory
because scheduling and workloads reuse two configuration names.
The script prints the temporary output directory and writes seven charts
under `figures`.

```bash
source setenv
result_dir=$(mktemp -d)
echo "$result_dir"
run_study() {
    local study=$1 config
    shift
    mkdir -p "$result_dir/$study"
    (
        cd "showcases/flexray/$study" || exit
        for config in "$@"; do
            rodas --release -u Cmdenv -c "$config" -r 0 \
                --result-dir="$result_dir/$study" --cmdenv-express-mode=true || exit
        done
    )
}

run_study wakeup PassiveWakeup StarWakeup SequentialWakeup &&
run_study startup ClusterStartup LateIntegration SingleColdstarter &&
run_study synchronization OscillatorDrift NominalClocks NominalReference \
    FrequencyStep TemporaryFrequencyStep &&
run_study scheduling EarlierSlotEmpty EarlierSlotOccupied &&
run_study dependability Reference ChannelAFault RecoverableTargetIsolation \
    FatalTargetIsolation CorruptedRedundantCopy StarBranchIsolation &&
run_study workloads PhaseBefore PhaseAfter EarlierSlotEmpty EarlierSlotOccupied \
    FastContinuous FastSingleShot SparseContinuous SparseSingleShot \
    AOnly RedundantAB AOnlyFault RedundantABFault &&
python3 showcases/flexray/analyze.py all --results "$result_dir" --output "$result_dir/figures"
```

For implementation details, see [FlexRay anatomy](../../doc/project/design/flexray-anatomy.md), [model architecture](../../doc/project/design/flexray-model-architecture.md), and the [protocol verification record](../../doc/project/evidence/protocol/flexray/verification.md).
