# Scheduling work on one automotive ECU

Which task should run first when a packet arrives while a controller is
busy? An electronic control unit (ECU) is a computer in a vehicle. Here the
RODAS `AutomotiveEcu` runs periodic background work and handles incoming
packets on one CPU. **Preemption** lets a higher-priority job interrupt
a running one.

Compare the packet departure and the missed deadline together. Preemption
moves the departure from 8.5 ms to 4.5 ms, but the periodic job finishes
1 ms late. Both schedules keep the CPU busy for 8 of 12 ms (66.67%).
Utilization alone cannot tell you which job met its deadline.

The [network](EcuScheduling.ned) connects INET's `ActivePacketSource` to
the ECU and its output to `PassivePacketSink`. There is no link delay or
vehicle motion. The [service times](omnetpp.ini) are illustrative.

```mermaid
flowchart LR
    packet["8-byte packet at 2 ms"] -->|in| queue
    timer["Periodic release at 0 ms"] --> queue
    extra["Optional background input"] --> queue
    queue["Running and ready jobs<br/>bounded by capacity"] --> cpu["One fixed-priority CPU"]
    cpu -->|preempted job| queue
    cpu -->|background complete| done["Done"]
    cpu -->|foreground complete| output["FIFO output<br/>0.5 ms per packet"]
    output --> sink["Sink measures packet age"]
```

## Follow the two jobs

The periodic job starts at 0 ms, needs 6 ms of CPU time and is due at 7 ms. The foreground
packet arrives at 2 ms, needs 2 ms and is due at 4 ms. With preemption enabled,
the CPU saves the 4 ms left on the periodic job, completes the foreground
job exactly on time and resumes the periodic job. Output service proceeds
independently while the CPU is busy. The CPU deadline applies to processing.
The extra 0.5 ms of output service determines when the packet leaves.

```mermaid
sequenceDiagram
    participant B as Periodic job
    participant C as CPU
    participant F as Foreground job
    participant O as Output
    B->>C: 0 ms, start 6 ms of work
    F->>C: 2 ms, interrupt with 2 ms of work
    C->>O: 4 ms, CPU deadline met
    C->>B: 4 ms, resume with 4 ms left
    O-->>F: 4.5 ms, packet sent
    Note over B,C: 7 ms, periodic deadline missed
    C-->>B: 8 ms, complete
```

| Configuration | Foreground CPU completion | Packet sent | Job missing its CPU deadline |
|---|---:|---:|---|
| `Preemptive` | 4 ms | 4.5 ms | Periodic |
| `Nonpreemptive` | 8 ms | 8.5 ms | Foreground |
| `EqualPriority` | 8 ms | 8.5 ms | Foreground |

![CPU intervals, deadline misses and packet departures with and without preemption](schedule.png)

The figure reconstructs the first 10 ms from the release, preemption,
completion, miss and send vectors in release run 0 of each configuration.
The red mark identifies the missed deadline. In panel B the periodic job
occupies the processor when the waiting packet misses its deadline. In both
runs the processor is idle during the final 2 ms omitted from the figure.

## Run and check the example

After [building RODAS](../../../README.md#build-on-linux) and running
`source setenv` at the repository root, run these commands from this
directory. The first checks all twelve configurations. The second shows
the event log for one schedule.

```sh
python3 check.py --output /tmp/ecu-results
rodas --release -u Cmdenv -c Preemptive -r 0 --cmdenv-express-mode=false
```

The [check](check.py) runs each configuration once with seed 0. It compares
job IDs and event times, CPU utilization, response times and output latency
against the schedule. The sink independently measures packet age from the
original creation-time tag. Omit `--output` to discard the check's files.
Add `--plot schedule.png` to regenerate the figure with Matplotlib and the
OMNeT++ Python result analysis API.

| Additional case | Timing or boundary checked |
|---|---|
| `Repeated` | Three interruptions leave the original periodic job with exactly 6 ms of total CPU service. It finishes at 12 ms. |
| `Starved` | A waiting job misses its deadline at 4 ms even though it never runs during the 11 ms observation. |
| `InputFull` | The running job occupies the only CPU slot. The 2 ms arrival is dropped. |
| `OutputFull` | The second completed packet is dropped at 5 ms. The first leaves at 7 ms, freeing the slot for the simultaneous third completion. |
| `QueuedOutput` | With two output slots, the same three packets depart in order at 7, 11 and 15 ms. |
| `BackgroundEvent` | A packet at 1 ms triggers background work in place of the periodic timer. |
| `Instant` | Zero CPU and output times preserve the arrival timestamp. |
| `Shutdown`, `Crash` | Stopping aborts pending jobs and output. A packet arriving during downtime is ignored. Restart at 6 ms creates a fresh periodic job. |

## Use the ECU in a gateway

Set `gateway.hasProcessor = true` on a
[gateway scenario](../gateway/AutomotiveGateway.ned) to insert
[AutomotiveEcu](../../../src/rodas/applications/automotive/gateway/AutomotiveEcu.ned)
between the Controller Area Network (CAN) interface and its dispatcher. The module passes protocol registration
through `in` and `out` and forwards the original foreground packet, including
its tags. Configure `executionTime`, `priority` and `deadline` for foreground
traffic. Smaller priority numbers run first. Equal-priority jobs keep their
arrival order. A zero deadline disables checking. A miss is recorded once at
the due time and work continues.

Background jobs share `backgroundExecutionTime`, `backgroundPriority` and
`backgroundDeadline`. Set `period` above zero to release them starting
`startTime` after each startup. Each packet on `backgroundIn` or `linFrame`
signal also triggers one job. Set `backgroundSignalSourceModule` to a Local Interconnect Network (LIN)
bus or a common parent module to receive signals from all its LIN buses.
Background work produces no output. The model assumes a single core,
fixed service demands and zero context-switch cost.

`capacity` counts running, suspended and waiting jobs. `outputCapacity`
includes any packet currently receiving output service. Either full buffer
rejects the new arrival. `ecuCompleted` counts CPU completions even when the
output overflows. `ecuSent` counts actual departures. Use the job IDs in the
event vectors or the `ECU event=` log lines to distinguish overflow before
execution from overflow after completion. `ecuResponseTime` ends at CPU
completion, `ecuLatency` ends at output, and `ecuBusy:timeavg` includes
downtime in the observation interval.
