# Should the car keep braking when reports stop?

**Holding the brake helped when the car had already detected a conflict. In
11 of 12 noisy approaches, the first warning came too late for that choice
to matter.** A second pedestrian exposed another risk. Waiting longer at the
first stop changed when the car reached the next person.

Open the [synchronized replay](../../../showcases/automotive/resilience/index.html)
locally in a browser with gzip stream support. Choose **Gap** and compare
Legacy with Fixed at 3.12 s. Both cars received the same roadside observations.
The baseline withdraws its request while the other car keeps the original
actuator timer running. Select a CAN FD frame to follow the numbered command
through Ethernet to the second bus. The two clocks advance together.

## What changes during an outage?

The [Phase 6 junction](../intersection/) retains its original controller by
default. In `Gap` the roadside station loses its position fix from 2.7 s to
5 s. The last measurement at 2.6 s still supports a warning at 3.04 s.
At 3.12 s, the first 20 ms step beyond the 500 ms observation lifetime,
the controller must decide what to do without fresh evidence.

| Policy | First brake onset | Time braking | Minimum pedestrian clearance |
| --- | ---: | ---: | ---: |
| Legacy, withdraw on expiry | 4.900 s | 1.180 s | Contact at 9.64 m/s |
| Fixed hold | 3.240 s | 3.040 s | 3.638 m |
| Predictive hold | 3.240 s | 3.040 s | 3.638 m |
| Kalman filter with uncertainty allowance | 3.240 s | 3.860 s | 4.748 m |

The last three policies continued issuing fresh commands every 200 ms
while retaining the old hazard. The remote observations themselves were
still subject to the 500 ms limit. The controller returned to an observed
hazard after 1.881 s in these runs.

To see where the policies disagree, select **Prediction**. This control
disables local sensing, suppresses further remote measurements after 2.6 s
and permits up to four additional seconds of retention. Predictive hold
projects the walker beyond the lane margin and waits 200 ms for confirmation
by continued projection. It withdraws at 6.28 s. Fixed hold reaches the
time limit at 7.12 s, as do the filtered policy and an additional
unfiltered uncertainty control. The [policy notes](policy.md) describe the
covariance model, association gates, reliability weights and state signals.

## When holding longer causes a second conflict

In **Repeat** the baseline stops twice and leaves 3.072 m of clearance.
The filtered car releases the first brake at 7.1004 s, about one second
later. The second walker reaches the lane centre at 8.60 s and the car's
front reaches the pedestrian's near edge around 9.32 s. The centre
arrival times differ by more than the 300 ms threshold, yet the pedestrian
still overlaps the car's width. The filtered car makes only one intervention
and reaches sampled contact at 5.72 m/s.

A [follow-up in both builds](../../../tests/reports/black-box/18/README.md#second-encounter)
added a 0.8 m arrival allowance. It restored the second intervention and
left 4.785 m clearance. This value was selected after examining the
failure. Applying it to the same twelve noisy pairs reduced contact
from eleven cases to ten and left the near-miss route free of braking.
The [extra runs](../../../tests/reports/black-box/18/allowance-0.8m.csv)
reuse the original seeds. Before adopting this setting, test a wider set
of near misses and compare the times during which each road user occupies
the crossing.

The [follow-up study](../prediction/) compares physical overlap on
angled paths and six new seeds. It preserves the second encounter and
shows why a late intervention can also worsen a near miss.

## What the paired trials establish

Each of 12 seeds supplies one approach per policy on each of two routes.
The roadside sensor misses detections with probability 0.30 and adds
independent position errors with 0.4 m standard deviation per axis.
A separate receiver stream discards delivered packets with probability
0.20. The roadside fix is unavailable from 2.7 s until 4.7 s. Within each
route and seed, the checker compares the time-stamped sender detections
and encoded messages across all four policies. Local observations can
diverge after the cars take different actions.

| Policy | Contacts in NoisyGap | Mean change in clearance | Mean additional braking |
| --- | ---: | ---: | ---: |
| Legacy | 12 / 12 | Reference | Reference |
| Fixed | 11 / 12 | +0.321 m | 0.388 s |
| Predictive | 11 / 12 | +0.321 m | 0.380 s |
| Kalman | 11 / 12 | +0.416 m | 0.972 s |

Only seed 1 produced the early warning at 3.04 s. The other 11 first
warned at 4.70 s. All three alternatives therefore avoided contact in
the same single pair. The paired change in contact frequency was −8.3
percentage points with a 95% bootstrap interval of −25 to 0 points.
The [interval table](../../../tests/reports/black-box/18/paired.csv)
uses 2,000 resamples of the within-seed differences with random seed
7100. These intervals describe the limited variation in this experiment.
They cannot estimate real-world crash rates.

On **NearMiss**, the unbraked control cleared the pedestrian by 0.047552 m.
None of the four policies applied the brake on any of the twelve approaches.
The small lateral clearance occurs as the rear of the car passes the
walker. It does not imply a small separation between arrivals at the lane
centre. A result of zero unnecessary interventions on this route leaves
other near-miss geometries untested.

## Where the braking and communication limits appear

* **Dry, LateReaction, Ice and Saturated** enable the jerk-limited speed
  cap. Increasing the delay from 200 to 450 ms reduced baseline clearance
  from 2.751 to 1.616 m. A friction coefficient of 0.2 or a 2 m/s² actuator
  limit led to contact under both tested policies. The [road notes](road.md)
  separate commanded deceleration, the analytical stopping distance and
  SUMO's sampled response.
* **Complex** adds a turning vehicle, moving obstruction, adjacent traffic,
  cyclists and two simultaneous pedestrian crossings. **Slow** and **Fast**
  vary vehicle, walker and cyclist speeds together. The fast approach
  produced contact at 10.1744 m/s under both tested policies. The adjacent
  edge has no car-following interaction with the main lane.
* **Fresh** replaces the oldest waiting envelope on overflow and serves the
  newest waiting arrival next. A running check cannot be displaced. At
  320 ms per check the car accepted 15 observations from each sender,
  compared with 30 from the roadside alone in **Queued**. Both lost 15
  jobs and had essentially the same median accepted age. At 500 ms per
  check in **Overload**, no remote observation remained eligible. The
  [credential format](../intersection/trust.md) is experimental.
* **AdaptiveBurst** adds refresh opportunities for sensed objects within
  4 m of the crossing. The sender requests traffic class 1 for an urgent
  report and class 2 otherwise. The additional refresh interval increases
  from 100 to 300 ms at 10% local channel occupancy. Normal inclusion
  triggers still apply. The underlying congestion controller stays enabled.
  Under competing traffic the baseline accepted 28 observations and
  still reached contact. **Periodic** and **Mode2** instead compare the
  same 149 periodic payloads with median ages of 1.232 and 3.000 ms.
  The latter uses an abstract resource pool without a calibrated NR radio.

## Reproduce or resume

Use the [extended framework](../../../README.md#extended-framework) with
SUMO, libsodium and PyCryptodomeX 3.24.2. From the repository root with
the simulation environment active, run

```bash
make -j4 MODE=release
python3 examples/automotive/resilience/check.py --jobs 3
python3 examples/automotive/resilience/check.py --jobs 3 --seeds 12
```

The first invocation runs the 16 core cases. The second runs the full
148-case study. Each prints a fresh directory under `out/`. To continue
an interrupted study, repeat its command with `--resume DIRECTORY`.
A manifest binds the ordered runs to the build mode, RODAS library digest,
SUMO version and selected configuration, scene and NED inputs. It does
not fingerprint every external library or the Python analysis environment.
Each successful process publishes its own results directory by rename.
Partial directories remain available for diagnosis. The checker rereads
all completed runs before exporting CSV and compressed browser data.

To compact an older idle campaign after a successful replacement, add
`--archive-previous OLDER_DIRECTORY`. Both campaigns must use the same
mode and run list. Preview the older path first with the
[cleanup utility](../../../README.md#keeping-local-outputs-manageable).
See the [verification report](../../../tests/reports/black-box/18/README.md)
for measurement definitions and reproducibility limits.
