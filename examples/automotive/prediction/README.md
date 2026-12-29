# When braking changes who occupies the crossing

**The new predictor caught the second pedestrian, but late braking also
turned a near miss into contact.** Open the [paired replay](../../../showcases/automotive/prediction/index.html)
and compare Kalman hold with swept prediction. The [62 recorded runs](../../../tests/reports/black-box/19/comparison.csv)
keep both outcomes. The default controller remains `legacy`.

## Phase 8 · Predict the moving footprints

In [the preceding study](../resilience/), the car tested whether it would
reach a point at about the same time as a pedestrian. A walker can have
passed that point while still occupying the lane. In `Repeat`, the Kalman
controller missed the second encounter and the car reached contact at
5.72 m/s. With `policyMode="swept"`, the car detected conflicts at 3.00
and 7.18 s, braked twice and left at least 4.88 m of sampled clearance.

The [predictor](../../../src/rodas/applications/its/CrossingPrediction.h)
uses the front bumper and heading to express positions in the car's frame.
It advances the car straight ahead, accelerating up to the configured
approach speed, and projects each candidate along its measured velocity.
Every 5 ms through the two-second horizon it measures the distance from
the projected centre to the nearest point of the 4.5 m by 1.8 m rectangle.
A distance of at most 0.30 m produces a conflict. Checking the rounded
corners matters when the walker just misses the rear bumper. Cyclists use
the same simplified disc. The model cannot anticipate a turn.

The replay shows when the object overlaps the car longitudinally and
laterally. Each bar spans the first and last qualifying samples and can
include gaps. The decision uses the joint distance at a single instant.
After admission, the [Kalman hold rules](../resilience/policy.md) retain
each hazard separately. Clearance uses the heading-relative lateral
distance and requires at least the half-width plus the object radius.
Tracks can also expire. The controller checks new candidates while a
previous hazard is active.

### Two geometries and a clear control

The new paths tilt in opposite directions and reuse the vehicle routes
from the signalized junction. The same roadside detection and encoded
message logs were compared within each pair. A change in the car's motion
can still change local observations.

| Path | Kalman minimum clearance | Swept minimum clearance |
| --- | ---: | ---: |
| Oblique | 4.83 m | 4.62 m |
| Diverging | −0.30 m, contact at 10 m/s | 4.58 m |
| ClearAngle | 0.58 m, no braking | 0.58 m, no braking |

The [angled network](angled.net.xml) records the netconvert command
inputs in its header. The two paths cross the roadway geometrically.
SUMO uses non-interacting pedestrians. The outcome measure samples every
20 ms and can miss shorter contacts. The negative clearance saturates
at the negative pedestrian radius.

### Why the stopping margin matters

The margin subtracts the pedestrian radius and estimated braking distance
from the current longitudinal distance to the pedestrian. At 10 m/s,
200 ms of reaction and a 4.5 m/s² step in deceleration require about
13.11 m. With a finite jerk ramp, the model integrates the rising
deceleration before applying the lesser of the command limit and friction
times gravity. The perception parameters mirror the actuator in `Slick`
and `DelayedRamp`. They are explicit assumptions about the vehicle,
and the estimate excludes network latency and future object motion.

On the slippery road the initial estimate was 28.47 m with a margin of
−8.57 m. Braking still began, and sampled contact occurred at 5.84 m/s.
With a 450 ms delay on dry pavement the estimate was 17.82 m and clearance
remained positive. A negative margin indicates that the model cannot stop
short of the object's present position. It does not resolve whether
slowing will improve the encounter.

### The cost of a late intervention

Seeds 12–17 were outside the [previous twelve pairs](../../../tests/reports/black-box/18/README.md).
The small sample supports inspection of these approaches only.

| Route | Kalman contacts | Swept contacts | Kalman runs with braking | Swept runs with braking |
| --- | ---: | ---: | ---: | ---: |
| NoisyGap | 5/6 | 4/6 | 6/6 | 6/6 |
| NearMiss | 0/6 | 1/6 | 0/6 | 4/6 |

For NoisyGap seed 12, the first warning moved from 4.70 to 2.98 s.
In seeds 13–16 both controllers first warned at 4.70 s and reached
contact at 9.64 m/s. Look at **NearMiss seed 17 at 5.52 s** in the replay
to see the opposite effect. Without braking the rear bumper was at
x = 55.50 m, beyond the walker at x = 55 m. After braking it was at
54.67 m, leaving the walker alongside the car as they entered its width.
The first sampled contact speed was 7.31 m/s.

`Buffered` repeats the six near misses with `predictionSigma=0.25`.
For a new candidate the additional radius is one quarter of the square
root of the initial position variance plus the projected velocity and
process-noise terms in the [filter model](../resilience/policy.md).
The default adds zero. The buffered setting produced five contacts in
six approaches. This is a sensitivity experiment. Keeping the vehicle
in the crossing longer can make an uncertain observation more costly.

## Phase 9 · Which reports deserve airtime?

Five runs use the same competing traffic and the swept receiver. A
collective perception message (CPM) reports observed objects. `Motion`
uses the existing object inclusion rules. `TrafficAware` also refreshes
nearby tracks according to the channel busy fraction. `Risk` adds a
refresh for predicted conflicts within three seconds. `Deadline` adds
one only if the remaining stopping margin is at most 400 ms of travel at
the current speed. Both prioritize the entire qualifying datagram using
traffic class 1. They read an idealized shared ego position, heading and
speed from the current SUMO snapshot. No radio exchange supplies that
state. Only the sender's detected objects enter its prediction.

| Schedule | Roadside submissions | Minimum clearance |
| --- | ---: | ---: |
| Refresh every sample | 149 | 1.88 m |
| Motion | 30 | 1.58 m |
| TrafficAware | 53 | 1.88 m |
| Risk | 60 | 1.88 m |
| Deadline | 30 | 1.58 m |

All five first warned at 3.00 s and applied the brake at 3.20045 s.
Risk first requested priority at 2.001 s. The 400 ms rule never triggered
in this run. A separate 800 ms sensitivity run first requested it at
2.901 s with 7.79 m of margin and submitted 50 messages. Submission
counts alone say little about delivery under other loads.

## Phases 10 and 11 · Follow the warning through the network

The [urban corridor](../urban/) adds two roadside stations and a mobile
observer on three connected junctions. The [vehicle fault study](../brakefaults/)
returns to the controlled crossing and holds the Kalman policy fixed.
It isolates changes in the path between the warning and the actuator.
The single gateway outage left the car moving at 8.29 m/s at contact,
while the surviving backup path left 4.27 m of clearance.

## Reproduce the study

Use the [extended build](../../../README.md#extended-framework) with
PyCryptodomeX 3.24.2 available to Python. From the repository root after
sourcing the environment, run the following commands. Each campaign
directory belongs to a single ordered run list and build mode.

```bash
make -j4 MODE=release
root=$(mktemp -d "$PWD/out/prediction-XXXXXXXX")
python3 examples/automotive/prediction/study.py --full --jobs 3 --resume "$root"
python3 examples/automotive/check_prediction.py "$root"
python3 showcases/automotive/prediction/export.py "$root"
```

Omit `--full` for the 35-run comparison. It retains seed 12 and omits the
buffered and simultaneous-walker cases. Use a fresh directory, build
with `MODE=debug` and pass `--mode debug` to repeat in debug. The
[review](../../../tests/reports/black-box/19/README.md) describes the checks,
their limitations and the independent deadline sensitivity run.
