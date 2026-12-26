# When does a scheduled brake command miss the traffic update?

At 100 ms resolution, the domain layout tied the distributed layout 97 times
out of 100. At 1 ms resolution it was slower every time. The mean delay was
**3 ms at all six SUMO step sizes**.

The three delays at coarse resolution were each 100 ms. At fine resolution the
delays ranged from 1 to 5 ms. The [original benchmark](README.md) caught one
of those three 100 ms delays at 898 ms.

The traffic step is the time between two updates of vehicle motion in
SUMO. The incident phase is the time of the lead car's brake event
relative to those updates. Compare the time when the rear car's
actuator accepts a command with the first recorded speed change. A
scheduled FlexRay transmission can delay the first event by only a few
milliseconds and still shift the second by an entire traffic step.

![Actuation delay by incident time and a heat map of extra time to the first slower speed sample](phase.png)

*Figure 1. Each column represents one incident time. In A the closely
spaced distributed and zonal traces overlap at this scale. The domain
trace repeats every 5 ms, the FlexRay cycle length. In B each cell
compares two measured rear speed traces at the same incident time and
traffic step. Pale cells indicate equal first response times.*

| Traffic step | Domain later than distributed | Same sample | Mean extra time | Maximum extra time |
|---:|---:|---:|---:|---:|
| 1 ms | 100 / 100 | 0 | 3 ms | 5 ms |
| 5 ms | 60 / 100 | 40 | 3 ms | 5 ms |
| 10 ms | 30 / 100 | 70 | 3 ms | 10 ms |
| 20 ms | 15 / 100 | 85 | 3 ms | 20 ms |
| 50 ms | 6 / 100 | 94 | 3 ms | 50 ms |
| 100 ms | 3 / 100 | 97 | 3 ms | 100 ms |

The zonal layout had the same first slower sample as the distributed
layout in all 600 pairs. Its actuator took 1.506760 ms after engagement,
compared with 1.484334–1.490334 ms for distributed control and
2.146075–6.146075 ms for domain control. In every layout the actuation
delay for any given incident time stayed constant across the six traffic
steps. The radio delay was 0.248334 ms throughout.

### Why the mean stays the same here

The domain actuator missed the 900 ms submission for incidents at
896, 897 and 898 ms while the distributed and zonal actuators made it.
At 895 ms all three made it. At 899 ms all three missed it. The raw
actuator timestamps around this boundary confirm the transition.

| Incident | Distributed applied | Domain applied | Zonal applied | First slower sample, distributed / domain / zonal |
|---:|---:|---:|---:|---:|
| 895 ms | 896.486 ms | 897.146 ms | 896.507 ms | 1000 / 1000 / 1000 ms |
| 896 ms | 897.486 ms | 902.146 ms | 897.507 ms | 1000 / 1100 / 1000 ms |
| 897 ms | 898.486 ms | 902.146 ms | 898.507 ms | 1000 / 1100 / 1000 ms |
| 898 ms | 899.486 ms | 902.146 ms | 899.507 ms | 1000 / 1100 / 1000 ms |
| 899 ms | 900.488 ms | 902.146 ms | 900.507 ms | 1100 / 1100 / 1100 ms |

Each tested step of 5 ms or more is a multiple of the FlexRay period.
The same three incident offsets straddle each submission boundary.
At a 20 ms step there are five such boundaries, giving 15 delayed cases
of 20 ms each. At a 100 ms step there are three delayed cases of 100 ms
each. Both totals are 300 ms over 100 cases. At a 1 ms step the observed
delay cycles through the five integer values from 1 to 5 ms equally often.

The mean onboard delay difference was about 2.661 ms. The 3 ms mean
for sampled motion also reflects the integer incident grid and fixed
clock alignment. **Use actuator timestamps to compare the electronics
and report the distribution of sampled responses separately.** The
sweep found ties and changes in the size of the difference, with no
ranking reversal. A useful follow-up would vary the clock alignment and
include noncommensurate steps and submillisecond incident offsets.

The [individual measurements](phase.csv) use absolute incident time
and elapsed times from that instant. The [paired summary](comparison.csv)
uses distributed control as the reference. A positive delta means later
motion. All 600 triplets passed the timing test below, as did the 12
additional no-warning controls.

## Design

Use three electronics layouts, six traffic steps and 100 incident times
from 800 through 899 ms inclusive. All 1,800 conditions reuse the same
network, drivers, ECU demand and seeds. Each millisecond in the interval
gets equal weight. The resulting counts describe this grid, with no
assumption about the distribution of braking times in traffic.

Record lead brake engagement, the rear CAN command, actuation and the
first rear speed sample below the initial 15 m/s. Check that the warning
produces one command and one application. A paired comparison holds
the incident and SUMO step fixed. Sampling at integer milliseconds leaves
submillisecond behavior between points unresolved.

## Why run the whole model for each incident?

The rear car's `BrakeCanApp` encodes the generation time in each
Controller Area Network (CAN) frame. CAN inserts extra bits into long
runs of identical bits. The timestamp can therefore change the frame
duration even when the payload length stays at eight bytes. The 810
and 898 ms incidents took 236 and 238 µs on CAN. Reusing the delay of
one frame at every incident time would hide this effect.

After CAN reception, `AutomotiveEcu` spends 1 ms on the brake command.
In the domain layout `CanGateway` must then wait for the next assigned
FlexRay slot. The distributed layout uses a local actuator. The zonal
layout uses a central processor and scheduled Ethernet links. The
[platform diagram](README.md#starting-point-and-scope) shows the paths.

## Timing check

A SUMO step publishes the vehicle sample before submitting newly queued
commands. The first slower speed in this free-flow experiment should
therefore appear at the second step boundary strictly after actuation.
The checker evaluates this prediction with integer femtoseconds and
compares it with the recorded speed vector. It also checks the actual
sample spacing, incident time, architecture-specific module paths,
one 1 ms ECU job, one brake application, the initial speed and both seeds.
Two additional no-warning controls per step brake the lead car at 800
and 899 ms and require the rear car to remain at 15 m/s.

```mermaid
sequenceDiagram
    participant L as Lead brake
    participant D as Distributed
    participant G as Domain
    participant S as SUMO
    L->>D: 898 ms incident
    L->>G: Same incident in paired run
    D->>S: Applied at 899.486 ms
    Note over S: 900 ms sample and distributed submission
    G->>S: Applied at 902.146 ms
    Note over S: 1000 ms distributed slowdown and domain submission
    Note over S: 1100 ms domain slowdown
```

*Figure 2. Paired 100 ms runs from the original benchmark. A request
made at a boundary after the manager has run waits for the next update.
The prediction assumes an unobstructed speed change and would need to
be rechecked for competing controllers or a binding car-following limit.*

## Reproduce the sweep

Follow the [platform prerequisites](README.md#reproduce-the-experiments).
Use Python 3.11 or newer with Matplotlib. From the repository root run

```sh
source setenv
make MODE=release -j4
cd examples/automotive/platform
python3 phase_sweep.py --jobs 4 --results results/phase
python3 experiments.py compare phase results/phase
```

[The runner](phase_sweep.py) copies the original SUMO configuration with
absolute input paths and changes only its step length. Each simulation
lasts 1.15 s, long enough for the final possible response sample in these
configurations. OMNeT++ seed set 0 and SUMO seed 42 stay fixed. Each
process handles up to 20 runs to amortize loading the network definitions.
The output contains the generated inputs, logs, native result files,
filtered vector exports, two CSV tables and the plot. Allow several GB
of disk space. Add `--reuse` to the `phase_sweep.py` command to analyze
existing results. After an interruption, use `--resume` only with the
same model, build, configuration and seeds. Start a fresh output
directory when any of these change.

## Verification

The [release build](consolidation.md#which-results-have-been-reproduced)
reproduced both CSV files and the figure byte for byte. All 102 batches
finished, covering 1,800 study runs and 12 no-warning controls. The
analysis checked command counts and timestamps for each of the 600
combinations of warning time and step length across all three layouts.

Preserve the vector indexes even for the no-warning
controls, where an empty series confirms that no command arrived.
See [phase sweep recovery](consolidation.md#phase-sweep-recovery).
