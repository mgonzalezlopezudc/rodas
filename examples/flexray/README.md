# FlexRay cluster

Node 0 starts sending in slot 3 at 52.119037 ms on the passive bus. Node 2
first receives slot 3 at 62.150900 ms. Subtract those times and you’d assign
about 10 ms of delay to a wire whose sections take 125 ns each to cross.

Node 2 missed the first transmission while it was joining the FlexRay cluster.
The three electronic control units (ECUs) share a repeating schedule, but each
must establish where the cycle starts. Once they agree, you can compare copies
of the same frame on two channels.

## Follow one frame

In [FlexRayCluster](FlexRayCluster.ned), `FlexRayClusterConfiguration` reads
the XML schedule. Each `FlexRayNode` has its own clock. Its `FlexRayDemoApp`
writes a value into a transmit buffer. The `FlexRayController` decides when
the buffer can use the channel, and `FlexRayPhy` transmits the bits. A
receiver that has joined the schedule can deliver the value to its host.

```mermaid
flowchart TD
    config["XML schedule<br/>slot owners and cycle timing"] --> tx
    config --> rx
    app["Node 0 host<br/>writes a control value"] --> tx["Node 0 controller<br/>waits for static slot 3"]
    tx --> phy["Transmitting PHY"]
    phy -->|Channel A| medium["Passive bus or active star"]
    medium --> peer["Receiving PHY"]
    peer --> rx["Node 2 controller<br/>checks frame and timing"]
    rx --> observer["Node 2 host<br/>receivedOnA = 3"]
```

**Static slots** reserve a fixed time in every cycle. Node 0 sends its control
value in static slot 3 on channel A. **Dynamic slots** use a short interval
called a minislot when empty and take longer when occupied. Node 1 sends in
dynamic slot 87 every eighth cycle. Only the two-channel configuration also
uses slot 86.

## Run the three networks

After [building RODAS](../../README.md#build-on-linux), run `source setenv`
at the repository root. From `examples/flexray`, run the three named
configurations. Each selects its own schedule.

```sh
rodas --release -u Cmdenv -c PassiveBus -r 0
rodas --release -u Cmdenv -c ActiveStar -r 0
rodas --release -u Cmdenv -c MixedDualChannel -r 0
```

| Configuration | Connections | How node 0 wakes the other nodes |
|---|---|---|
| [PassiveBus](passive.xml) | A is a shared wire with two 125 ns sections. | Wakeup symbols propagate directly along the wire. |
| [ActiveStar](star.xml) | A connects the nodes through a device that forwards signals. Each branch adds 75 ns and forwarding adds 100 ns. | The first symbols wake the star. It forwards the remaining symbols to the peers. |
| [MixedDualChannel](mixed.xml) | A is the passive bus and B is the active star. | Node 0 wakes B first, waits for `READY`, returns to `CONFIG` and selects A for the second wakeup. |

Wakeup enables the bus drivers. Establishing shared timing is a separate
step called **coldstart**. Nodes 0 and 1 issue `ALLOW_COLDSTART`, which
allows them to initiate startup. Node 0 issues `RUN` first. Node 1 starts
listening before the first startup frame arrives. Node 2 can only join an
existing cluster. It aligns its clock using startup frames and joins after
two qualifying pairs of cycles.

## Results

Compare the `runIssued` time of node 0 with the last transition to
`controllerState = 1` (normal active operation) among the three controllers.
Then look at the first `receivedOnA = 3` on node 2. These measurements use
[run 0, seed set 0](omnetpp.ini), a 240 ms time limit and 1 fs resolution.
All times in the table are relative to simulation start.

| Configuration | Node 0 RUN | All nodes active | First slot 3 at node 2 | Slot 3 deliveries at node 2 |
|---|---:|---:|---:|---:|
| PassiveBus | 12 ms | 62.045875 ms | 62.150900 ms | 36 |
| ActiveStar | 12 ms | 62.045850 ms | 62.150875 ms | 36 |
| MixedDualChannel | 23 ms | 73.045825 ms | 73.150850 ms | 34 |

All three networks took about 50.046 ms from `RUN` to the last node joining.
The [host program](omnetpp.ini) schedules `RUN` 11 ms later for two channels
to allow both wakeups. This leaves fewer cycles for delivery before 240 ms.
In `PassiveBus`, node 0 started transmitting slot 3 at 52.119037 ms.
Node 2 joined later and received a subsequent occurrence of that slot.
Subtracting the two timestamps would include missed cycles in the apparent
link delay.

For the second comparison, inspect `frameTransmissionStarted` on both
physical layers of node 1 in `MixedDualChannel`. Channel A carried slot 86
first. Channel B skipped past the empty minislot and started slot 87 at
76.034097 ms. A started slot 87 at 76.061094 ms, about 27 µs later.
The frame ID identifies a place in the dynamic sequence. Its actual start
depends on earlier traffic on that channel.

## Timing and schedule

The XML files use the Basic Configuration 1a schedule described in
[PCTS10 chapter 3](../../doc/project/evidence/protocol/flexray/standards.md).
Each cycle lasts 5 ms.

| Segment | Duration | Purpose |
|---|---:|---|
| Static | 85 × 35 µs | Slots 1 and 2 carry startup and synchronization frames. Slot 3 carries the two-byte value padded to eight 16-bit words. |
| Dynamic | 219 × 9 µs | A frame here carries one 16-bit word. |
| Symbol window | 40 µs | Time reserved for protocol symbols. |
| Network idle time | 14 µs | A quiet interval that allows clock adjustment. |

The transmission opportunity, or action point, is four shared time units
(macroticks) into a slot or minislot. The oscillators count local ticks
(microticks) of nominally 25 ns with drifts of −100, +100 and 0 ppm. Each
controller adjusts its rate and offset to align slot boundaries while the
physical layer times the bits with its local oscillator. To assess alignment,
group `cycleStarted` timestamps by cycle number. Across cycles 24–39, the
largest difference between any two nodes was 0.237 µs on either single
channel network and 0.256 µs on the mixed network.

The schedule compensates for propagation. Between the two coldstarters
the correction is 5 microticks on the bus (125 ns) and 10 on the star
(250 ns). Node 2 uses the midpoint of the two bus path delays, rounded
down to 7 microticks. Startup offsets use the static action point and
the second bit of the first byte start sequence. If you change the drifts,
check the allowed fractional oscillator deviation, `gClockDeviationMax`
(300 ppm here). See [PS10 §§3.2.6 and 8.4.2](../../doc/project/evidence/protocol/flexray/standards.md).

The [measurement record](../../doc/project/evidence/model/flexray/results.md)
explains how to export the vectors. The [FlexRay showcases](../../showcases/flexray/index.rst)
explore wakeup, late integration, clock alignment and dynamic-slot timing.
