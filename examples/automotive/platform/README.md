# From a wireless warning to a slower car

Three cars travel at 15 m/s. At 898 ms the front car brakes and sends a radio
warning to both followers. Watch the rear car at 1 s. With two of the three
controller layouts it’s already slowing down. With the third it’s still doing
15 m/s.

See [protected braking](../communications.md#2-detecting-a-damaged-brake-command) for a CAN FD and FlexRay fault comparison.

The distributed and zonal layouts delivered the brake command just before the
900 ms traffic update. The domain controller delivered it just after. **A 2.66
ms difference in delivery delayed the first visible speed change by 100 ms.**
Move the warning to 810 ms and all three layouts catch the same update.
Compare [the six runs](#when-does-the-communication-delay-matter) before
interpreting the other [measurements](measurements.csv).

## Follow one command

With [RODAS built and activated](#reproduce-the-experiments), run
`rodas --release -u Qtenv -c DomainVisualized -r 0` here. Pause at
813 ms. Both followers have accepted the warning, but only the rear
car's controller drives the brake command in the panel. Pause again
at 900 and 1,000 ms to see the difference between submitting a speed
request and observing its effect. The [Qtenv guide](../visualization.md)
explains how the panel matches events. For a browser view, use the
[interactive replay](../../../showcases/wireless/itsg5/replay/#follow-one-warning-through-the-vehicle).

Now compare `DomainOutageVisualized` and `DomainCutSingleVisualized` at
813 ms. The first run loses the command before the gateway makes either copy.
In the second, the Ethernet monitor still receives its copy but the
FlexRay link to the actuator is cut. Look for the last successful stage
on each branch.

## Starting point and scope

The [earlier experiment](../connected/) used a fixed eight-byte payload
and a one-shot actuator. Here each message describes the current brake
request. The three layouts put the electronic control unit (ECU) in
different places. A distributed layout places the ECU by the actuator.
A domain controller groups related functions, here braking. A zonal
layout groups devices by location and sends their data to a central computer.

```mermaid
flowchart TD
    W["Lead car sends ITS-G5 warning"] --> R["Rear station accepts the warning"]
    R --> C["Command on CAN"]
    C --> D["Distributed brake ECU"]
    C --> G["Domain controller"]
    C --> Z["Front zone"]
    G --> H["CanGateway"]
    H --> F["Scheduled FlexRay slot"]
    H --> E["Ethernet monitor only"]
    Z --> U["Ethernet uplink"]
    U --> P["Central computer"]
    P --> T["Time-aware Ethernet egress"]
    T --> A["Actuator"]
    D --> A
    F --> A
    A --> S["SUMO command submission"]
    S --> M["Next observed motion"]
    L["Optional LIN body traffic"] -. competing work .-> P
```

*Figure 1. The three alternative command paths. Only one layout drives the
rear vehicle in a run. LIN activity can compete for processor time.*

### How the RODAS modules work together

1. **Turn the radio warning into a brake request.** The warning is a
   Decentralized Environmental Notification Message (DENM) sent over
   ITS-G5, the vehicle radio link. The rear DENM service uses the
   originating station and sequence number to identify each event.
   `BrakeCanApp` combines the active requests into one eight-byte
   command on the Controller Area Network (CAN). Suppose two warnings
   are active and one is cancelled. The cancellation bit is set but the
   requested deceleration remains positive. A FlexRay buffer can replace
   an older command before its slot. The [multi-event actuator](../connected/multi-event.md)
   can recover the current demand from the latest command even if it missed
   an intervening change.
2. **Add background work.** Door and mirror signals use the
   [Local Interconnect Network (LIN)](../lin/), a scheduled bus.
   In the loaded comparison two LIN clusters each
   completed 200 door and mirror frames in 2 s. The same 400 frame
   completions release work in each layout.
3. **Check the command bytes.** The [brake payload](../../../src/rodas/applications/automotive/vehicle/BrakeCommand.h)
   defines its own fields. For a separate example of mapping physical
   values to bits using CAN and LIN signal databases, see the
   [signal experiment](../signals/dynamic.md).
4. **Account for computation.** [`AutomotiveEcu`](../ecu/) schedules
   foreground and background tasks on one processor. A deadline miss
   records lateness and processing continues. A full input or output
   buffer can instead lose the job. The model tracks those outcomes
   separately. Here the foreground job needs 1 ms by default and has a
   2 ms relative CPU deadline.
5. **Route the command.** [VehiclePlatform.ned](VehiclePlatform.ned)
   keeps the same road, cars and warning service for all layouts.
   In `Distributed`, `VehicleCommandAdapter` extracts the CAN payload,
   and the local ECU passes its result to `BrakeCommandSink`. In
   `Domain`, the ECU feeds [`CanGateway`](../gateway/routing.md).
   `BrakeActuator` listens to FlexRay slot 3. The Ethernet copy goes
   only to `GatewayPayloadVerifier`. In `Zonal`, two adapters send the
   command first to the central ECU and then to `BrakeCommandSink`
   over Ethernet. A gate controls when the second link can transmit.
6. **Follow one warning end to end.** The [interactive
   replay](../../../showcases/wireless/itsg5/replay/#follow-one-warning-through-the-vehicle)
   joins a warning by packet identity and action, then tracks the command
   by serial and generation time. The speed comparison uses a matching
   no-warning run. The older motorway replay remains separate.
7. **Measure timing and failure effects.** [The checker](check.py) joins
   each log with its own vector and scalar results by run ID. It checks
   the original brake time, delivery count, command lifetime, CPU
   deadlines, link observations and sampled speeds. A missing response
   leaves the latency field empty in the exported table.

```mermaid
flowchart LR
    subgraph Front
        V["Rear car radio"] --> C["CAN or CAN FD"]
        C --> L["Left zone"]
        R["Right zone"] --> A["Brake actuator"]
    end
    subgraph Rear
        B["Left LIN cluster"] --> X["Left telemetry"]
        D["Right LIN cluster"] --> Y["Right telemetry"]
    end
    L -->|Ethernet| P["Central ECU"]
    X -->|Ethernet| P
    Y -->|Ethernet| P
    P -->|Scheduled path 0| R
    P -. Optional scheduled path 1 .-> R
```

*Figure 2. Zonal data flow with body traffic. Each Ethernet arrow is a
separate 100 Mbit/s link with 1 µs propagation. The links meet at the
processor. The comparison isolates egress scheduling and CPU contention.
It does not model a shared switch fabric, a full wiring harness or a
complete powertrain.*

For the two other layouts, each LIN frame releases the same amount of work
at local completion. In the zonal layout it releases work upon Ethernet
reception. With 1 ms per job the 401 completions in each loaded case
consumed 401 ms of CPU time, or 20.05% of the 2 s run. The LIN jobs arrive in pairs. One
waits while the processor runs the other. The processor happens to be
idle at the instant of the brake command.

### Trace one event

In `Domain` a warning at 810 ms reached the rear radio at 810.248334 ms.
The recorded application bytes were `01 0000032a 03e8 2d`. They represent
serial 1, generation time 810 ms, 1000 ms remaining and 4.5 m/s² demand.
Read the multibyte fields most significant byte first. The high bit of
the last byte marks a withdrawal. The other seven bits give the demand
in steps of 0.1 m/s². The time field is truncated to milliseconds. To
measure end-to-end delay, use the original simulation timestamps.

```mermaid
sequenceDiagram
    participant R as Rear radio
    participant E as ECU
    participant G as Gateway
    participant M as Ethernet monitor
    participant A as FlexRay actuator
    participant S as SUMO
    R->>E: CAN completes at 810.484334 ms
    E->>G: CPU finishes at 811.484334 ms
    G->>M: Mirror arrives at 811.491094 ms
    G->>A: Slot 3 arrives at 812.146075 ms
    A->>S: First target queued immediately
    Note over A,S: Nine 10 ms control updates submitted at 900 ms
    Note over S: First lower speed sampled at 1000 ms
```

*Figure 3. Event times from a single domain run. Ethernet reception
confirms the forwarded bytes. Only the FlexRay path actuates this car.
The first lower speed sample was 14.595 m/s.*

![Interactive replay of a radio warning, the vehicle electronics and rear speed relative to a no-warning run](../../../showcases/wireless/itsg5/replay/connected.png)

*Figure 4. In the interactive version, select the warning and jump to a
stage to inspect the recorded time and bytes. A missing observation alone
cannot identify a failure. The branch and link annotations use the matching
vector files.*

## Timing results

![Four panels showing the measured path delays, incident phase effect, traffic step sweep and cost of a missed FlexRay slot](timing.png)

*Figure 5. All times are relative to the lead car's brake event. A shows
one 810 ms incident in each layout. B repeats the comparison at 898 ms.
C varies the traffic step in the distributed layout. D uses the same
1 ms gateway service and slot assignments in three valid clusters.*

### When does the communication delay matter?

SUMO simulates road traffic. Its RODAS manager samples motion before
submitting the pending speed requests. The earliest possible effect is
therefore at the following sample.
With 100 ms steps a command that arrives at 899.5 ms makes the 900 ms
submission. One that arrives at 902.1 ms waits until 1,000 ms. This accounts for a
100 ms difference in the observed reaction to the later incident.

| Vehicle layout | Time to actuator, 810 ms event | Time to actuator, 898 ms event | Time to first slower sample, 810 / 898 ms event |
|---|---:|---:|---:|
| Distributed | 1.484 ms | 1.486 ms | 190 / 102 ms |
| Domain | 2.146 ms | 4.146 ms | 190 / 202 ms |
| Zonal | 1.507 ms | 1.507 ms | 190 / 102 ms |

To verify the difference in the replay, stop at 1.000 s. The rear
speed in `DistributedLate` and `ZonalLate` is 14.955 m/s. In
`DomainLate` it is still 15 m/s. At 1.100 s the domain car has also
slowed, to 14.550 m/s. The table gives elapsed delays. Add the incident
time to recover those clock readings.

![The 898 ms warning reaches the distributed and zonal actuators before 900 ms. The domain command reaches the actuator at 902.146 ms, so the first lower speed sample arrives one traffic step later.](../../../doc/src/users-guide/figures/automotive_brake_update_timing.svg)

*Figure 6. Follow one column down the diagram. Blue marks the first
speed request submitted to SUMO and green marks the first slower sample.
The rows show event order. The clock labels show simulation time.*

At a fixed 810 ms incident, the distributed actuator delay stayed at
1.484 ms across the six traffic steps. For steps of 1, 5, 10, 20, 50 and
100 ms, the first lower speed appeared after 3, 10, 20, 30, 90 and 190 ms.
The 898 ms incident gave 3, 7, 12, 22, 52 and 102 ms. The two incident
phases show why a single traffic step and one incident time are insufficient
to characterize timing sensitivity.

### Which stage changed the result?

| Factor and fixed conditions | Observation in this experiment |
|---|---|
| Classical CAN at 500 kbit/s, offered background occupancy 10, 30, 50, 70, 90% | Measured occupancy was within 0.022 percentage points of each target. CAN transfer took 236, 236, 271.666, 236 and 321.267 µs. A command can arrive between frames even at high utilization. |
| CAN FD with bit-rate switching on the zonal input | CAN transfer fell from 236 to 107 µs. Both commands waited for the same Ethernet gate and reached the actuator after 1.50676 ms. |
| Zonal egress with no gate, 0.5 ms closed/open or 5 ms closed/open | Actuation took 1.498, 1.507 and 5.007 ms. The time-aware gate starts closed. |
| Distributed ECU execution of 0.1, 1, 5 and 10 ms | The CPU missed its 2 ms deadline at 5 and 10 ms. The late jobs still ran to completion. |
| Zonal ECU with a 3 ms job released at 810 ms and every 10 ms thereafter | Preemption kept the foreground response at 1 ms. Without preemption it took 3.509 ms, missed one deadline and reached the actuator after 4.507 ms. |
| Domain gateway service of 0, 0.1, 0.5, 1 and 5 ms | The first three commands made the 812.146 ms slot. Both longer services reached the 817.146 ms slot. |
| [FlexRay cycle](../gateway/cycles.md) of 2.5, 5 or 10 ms, 1 ms gateway service | Missing one opportunity increased the total from 2.146 ms to 4.646, 7.146 or 12.146 ms. |

The CAN load cases vary the period of one lower-priority frame with
identifier `0x500`, eight `0xAA` bytes and first release at 200 µs. Its
228 µs occupancy includes intermission. The checker adds nominal-rate and
fast-rate occupancy from the bus, then divides by the run length. The
matched `Load` cases instead combine a 400 µs CAN period with the two
LIN clusters. They reached 57.001% CAN occupancy. CAN transfer increased
to 415.666 µs in all layouts. The domain path retained the original slot.

### What survives a failure?

| Injected condition | Independent observation | Rear actuator |
|---|---|---|
| `NoWarning` | Front car brakes with broadcast disabled | No command |
| `DistributedCut` | The CAN receiver accepts ID 0x101 in place of 0x100 | No CPU job or actuation |
| `DomainOutage` | Gateway drops one arrival during [800, 900) ms | No actuation |
| `DomainCutSingle` | Actuator branch on star A isolated at 805 ms, only A carries the command | No actuation |
| `DomainCut` | Same isolation, command on A and B | Once on B at 813.146 ms |
| `ZonalCut` | The only actuator link is disabled | No actuation |
| `ZonalSurvivor` | Link 0 disabled, link 1 receives a copy | Once at 811.507 ms |
| `ZonalReplicated` | Both receiver sockets deliver a copy | Once at 811.507 ms |

A FlexRay star connects each node to a separate branch. Channels A
and B each have their own star in `DomainDual`. Both run fault-free. The arrival
time equals the surviving B path. The dual-star cluster has different
startup timing from the passive single-channel cluster. Compare the cut
cases with their own healthy controls. The Ethernet copies use independent
scheduled links and application-level duplicate suppression. This tests
the effect of losing a copy without implementing IEEE 802.1CB. The CAN
filter error, gateway outage and failed links are different mechanisms.
These runs provide no failure probabilities or reliability ranking.

### Vehicle motion and limitations

All three cars start at 15 m/s with 50 m between consecutive front bumpers.
The default one-second warning produced a minimum rear speed of 10.545 m/s
in the three baseline runs. The five lost or absent command cases held
15 m/s. In the three `Stop` cases the warning lasts four seconds. The
rear car travelled 25.754 m from incident onset to its first zero-speed
sample in each case. The checker advances its last pre-incident position
at the initial 15 m/s to obtain the position at onset. No stopping distance
is reported for a run that never reached zero.

The minimum sampled front-to-front spacing after the incident was 50 m
for the middle and rear cars, and 21.091 m for the front and middle cars
in the sustained-stop runs. The rear car receives a warning about the
front car. The intervening car follows SUMO's own car-following rules.
These spacings are longitudinal position differences including the length
of the car ahead. The experiment cannot establish real braking performance
or collision risk.

## Choose a follow-up study

Use the [campaign guide](consolidation.md) to compare saved tables,
estimate disk use or resume an interrupted study. The linked reports
describe their own simulation conditions. In particular, the short-gap
studies make the middle car brake independently.

| Question | Study and comparison |
|---|---|
| How often does a missed update matter? | [Timing](phase-study.md) varies the warning time across 100 offsets and six traffic step sizes. |
| How far does the rear car travel? | [Braking](braking.md) adds CAN traffic, CPU contention and warning loss. |
| When do the cars touch? | [Clearance](clearance.md) varies the initial gap and braking strength. |
| Does repeating a warning help? | [Repetition](resilience.md) compares one and three submissions for the same road and radio conditions. |
| Can the radio guide repeat timing? | [Adaptive scheduling](adaptive.md) compares fixed spacing with a choice based on channel occupancy. |
| Can position reports predict urgency? | [Stopping margin](risk.md) estimates how long the rear car can wait before braking. |
| Does knowing the brakes help? | [Braking capability](capability.md) compares estimated and known deceleration limits. |
| How should the sender use a delivery deadline? | [Deadline scheduling](deadline.md) combines delivery measurements with the estimated time left. |
| Does an earlier warning find a busy processor? | [Queueing](queueing.md) varies radio traffic and whether braking can interrupt another job. |
| How quickly does the sender sense congestion? | [Burst timing](onset.md) moves the competing transmissions across the warning time. |
| Can local measurements replace a forecast? | [Local sensing](localbusy.md) varies packet timing and includes false alerts. |

The [research notes](../research/) explain the choice of timing and
traffic variables. The results describe these models and settings.
They do not predict real stopping distances.

## Reading the warning studies

In the studies from [braking](braking.md) onward, the middle car
brakes independently of the radio. This lets you compare the rear
car's response while keeping the motion of the car immediately ahead
the same. The rear car can slow down even when the radio warning is lost.

```mermaid
flowchart TD
    F["Front car brakes"] --> W["EmergencyBrakeApp requests a warning"]
    W --> R{"Rear car accepts a copy?"}
    R -->|Yes| E["BrakeCanApp sends a command to the ECU"]
    E --> A["Actuator requests lower speed"]
    M["Middle car brakes independently"] --> C["SUMO car following"]
    R -->|No| C
    A --> S["Rear car motion"]
    C --> S
    S --> G["Measure clearance to the middle car"]
    M --> G
```

*Follow both paths to the rear car. Car following remains active when
a warning arrives. A contact is an overlap between the rear and middle
cars in the traffic model.*

An **episode** specifies the vehicles, radio conditions and timing for
a matched set of runs. A **policy** tells the sender when to submit
another copy of the warning. A submission can wait for radio access,
and a transmission can still be lost. Compare these observations in
order.

1. Did the receiver accept any copy? In the [repetition table](resilience.csv)
   a blank `attempt` means no copy reached the rear application.
2. Did the actuator get the command in time? Compare `accepted_ms` and
   `applied_ms` with `slower_ms`. The first two can be empty even when
   SUMO records a slowdown from car following.
3. Did changing the policy change contact? Compare runs for the same
   episode. If both policies made contact, better delivery alone did
   not avert it. Include missing warnings in the contact count.

For example, the [deadline policy](deadline.md) prevented three contacts
and added none compared with the threshold policy. The net reduction is
3 ÷ 128, or 2.34 percentage points. The other 125 episodes tell you
how often the two policies agreed. Only those three changed outcomes
tell you which policy won a direct comparison. The paired test
(McNemar's test) uses those changes to assess how much evidence there
is for a difference.

Uncertainty intervals in these studies describe variation across the
simulated scenarios. They cannot account for inaccuracies in the road,
driver or radio models. Multiple policies on the same road incident
still contribute just one independent episode.

## Reproduce the experiments

Follow the [Linux build instructions](../../../README.md#build-on-linux)
for OMNeT++ 6.5.0, INET and embedded SUMO. Stock INET 4.8.0 works for
this 50-run comparison. Use the [extended build](../../../README.md#extended-framework)
for studies with competing radio traffic. In the same Bash session,
start at the RODAS root with Python 3.11 or newer and Matplotlib for
the plot.

```sh
source setenv
make MODE=release -j4
export RODAS_MODE=release
cd examples/automotive/platform
out=$(mktemp -d)
python3 check.py --jobs 4 --results "$out/architecture" \
    --plot "$out/architecture/timing.png" --replay "$out/architecture/connected.html"
python3 experiments.py compare architecture "$out/architecture"
python3 check_sink.py
echo "$out/architecture/connected.html"
```

Open the printed file locally. The replay contains the 37 cases that
share a 2 s duration and a 100 ms traffic step. Compare `DomainLate`
and `ZonalLate` at 1 s. The benchmark saves a log per case, SUMO
configurations for the step sweep, native results in `results/`, a
filtered `observations.csv` and `summary.csv`. The comparison checks the
summary against [measurements.csv](measurements.csv) byte for byte.

Repeat the `check.py` command with `--reuse` to reanalyze the same
recordings or with `--resume` after an interruption. Keep the same
output directory. A fresh run refuses to overwrite existing evidence.

The checker saves an export receipt in `observations.csv.json`. It
reuses the CSV only when the ordered result files, vector indexes and
timestamps, filter, exporter build and CSV still match. Remove the
receipt to force a fresh export. The campaign still checks the raw
evidence first and repeats the measurements.
Keep the log prefix and module levels in [omnetpp.ini](omnetpp.ini).

Each of the 50 conditions uses run 0, OMNeT++ seed set 0, SUMO seed 42
and no warm-up. Forty-seven cases last 2 s and three sustained-stop cases
last 5 s. These are targeted comparisons, with two incident phases at
each of six traffic steps and separate sweeps of the other factors.
The timing, traffic and failure levels are experimental choices. A repeated
run checks reproducibility under the same seeds. Independent traffic
samples would be needed for uncertainty estimates.

## Verification record

A release run with OMNeT++ 6.5.0, stock INET 4.8.0 and SUMO 1.25.0
reproduced the 50-row table and timing figure byte for byte. The checker
exported 1,020 scalars and 787 vectors and generated the 37-run replay.
The four [lifecycle checks](../connected/multi-event.md#what-survives-a-restart)
also passed. The [visualization comparison](consolidation.md#post-merge-visualization-check)
found the same timings and motion with the panels enabled and disabled.
For the follow-up studies, see the [scope of the reruns](consolidation.md#which-results-have-been-reproduced).
