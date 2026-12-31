# Which pedestrian triggered the warning?

Two pedestrians are visible to the roadside station. One walks along the
pavement while the other turns across the road. Reversing their order in
the Collective Perception Message (CPM) leaves the first warning at 4.102 s.
Losing the segment that contains the crossing pedestrian removes the warning,
even though other objects still reach the car.

The [original experiment](README.md) remains the default. The
[multi-object configurations](multi.ini) use the same road, car, observer
and delivery van. Both pedestrians follow SUMO routes. Some controls add
two synthetic detections, a cyclist travelling east at 2 m/s and a parked
car. They exercise classification and inclusion without changing SUMO
traffic. All results below use the [recorded local builds and inputs](../../../tests/reports/black-box/15/README.md).

## Start with the same observations

With [extended INET](../../../COMPATIBILITY.md), SUMO 1.25.0, Pycrate 0.8.1
and the [six ASN.1 files](../../../_scripts/extension-asn.sha256), load the
RODAS environment and run from the project root.

```bash
make -j4 MODE=release
python3 examples/automotive/perception/check_multi.py ../rodas-standards/source/etsi --jobs 4
```

The [checker](check_multi.py) prints a fresh directory under `out/`. Open
`comparison.csv` for one row per run, then follow `run.log` and the result
vectors in a case directory. To inspect just the loss experiment, run

```bash
cd examples/automotive/perception
rodas --release -u Cmdenv -f multi.ini -c Lost -r 0
```

The ideal control samples every 100 ms. The roadside station generates
a report 1 ms after sampling and the observer waits 3 ms. In the fixed
delivery runs, the encoded bytes reach the receiver another millisecond
later. Comparing these cases first separates application decisions from
radio scheduling. The sensors stop sampling at 9 s so the 12 s window
includes track expiry and release of the brake request.

| Inputs available to the car | First warning | Accepted remote objects over the run |
| --- | ---: | ---: |
| Local sensor alone | None | 0 |
| Local and roadside | 4.102 s | 36 |
| Local and moving observer | 4.104 s | 35 |
| Local and both stations | 4.102 s | 71 |

These are accepted measurements, so one walker can contribute many entries.
The car receives no warning from the parallel-only or late-arrival scene.
Moving the observer's processing delay from 3 to 53 ms leaves the first
warning at 4.102 s because the roadside report still arrives first.

## Follow one track across stations

Search the `Multi` log for `Detection walker` at 4.1 s. The roadside station
assigns ID 1688 and the observer assigns 51913 with the supplied seeds.
At 4.102 s the car flags `100/1688`. At 4.104 s an estimate can contain
both `100/1688` and `101/51913`. The two local IDs carry no shared identity.
The sensor uses the SUMO name to maintain local continuity, and the checker
uses that name to score associations offline. Only the measured states and
station-qualified keys reach the predictor.

The [receiver](../../../src/rodas/applications/its/CrossingTracks.cc)
projects each measurement to the decision time. Two estimates may match
when they have the same class, come from different stations and differ by
at most 3 m in position and 2 m/s in velocity. A group can merge only when
each member sees the same candidate set. For example, when two walkers
at one station could both match a single observation at another, the
receiver keeps all three estimates separate.

`Separate` retains every source. `Freshest` takes the most recent projected
member of a matched group and `Multi` averages its members. The first
warning was identical for the three policies. Keeping sources separate
produced 125 decisions with duplicate estimates of the same actor, compared
with zero for either matching policy. The checker counts each evaluation
with duplicates once. A false merge is a group containing several truth
labels. Repeated evaluations of such a group count separately.

The sender retires a track on a missed detection and reserves its ID for
60 s from last detection. Reacquisition can therefore give the same person
a new ID while the receiver still has the old estimate. The receiver accepts
measurements through 500 ms of age and removes expired states on evaluation
and SUMO steps. An old estimate can coexist with a new one without either
being a wire duplicate. The 60 s boundary is tested with a controlled clock
in the [native fixture](../../../tests/unit/CrossingTracks_1.test).

## Lose one part of a report

At 4.100 s the roadside sensor observes four objects. With an 80-byte
payload budget the 4.101 s generation event produces three CPMs. The
independent decoder checks the pavement walker in the first, the cyclist
and crossing walker in the second, and the parked car in the third. The
reported population remains four. Each valid segment can update the car
without waiting for its siblings.

| Treatment of the second segment | Accepted objects | First warning |
| --- | ---: | ---: |
| Ordinary delivery or duplicate | 4 | 4.102 s |
| Reverse segment order | 4 | 4.103 s |
| Age 499.999 ms | 4 | 4.599999 s |
| Age 500 ms | 4 | 4.600000 s |
| Age 500.001 ms or loss | 2 | None |

The age starts at measurement. For example, the 499 ms delivery delay in
`AtLimit` consumes the rest of the 500 ms allowance after 1 ms of processing.
The receiver uses each object's measurement delta, so receiving a younger
sibling cannot refresh the crossing observation.

## Change visibility, measurement error and radio traffic

The 60-degree observer field of view reduces visible samples across the
three sensors from 435 to 315. The `Noise` comparison pairs two seeds
across three horizontal position standard deviations (0, 0.25 and 1 m)
and three miss probabilities (0, 0.1 and 0.3). The two noisy levels scale
the same random draws. These are sensitivity settings. Real sensor error
distributions and track association within the sensor are outside the model.

For scoring, the first sample where the walker reaches the lane centre
at y = 58.4 m defines a reference time. A warning about that walker in
the preceding three seconds, including both endpoints, counts as in
the window. This retrospective window was chosen for this comparison.
With 1 m error, two of six runs warned more than three seconds early.
The sample is too small to estimate a deployment false-alarm probability.

`Radio` sends the segments over ITS-G5. `Loaded` enables background
Cooperative Awareness Messages, and `Unregulated` also disables the
decentralized congestion control gate. All three offer the same 80 encoded
CPMs. Across all stations and packet types, the radio transmission count
rises from 84 to 148 with background traffic. At the car the mean busy
fraction across 120 consecutive 100 ms windows rises from 0.165% to
0.242%. First warnings occur at 4.101240, 4.103248 and 4.101240 s,
respectively. This is a light-load comparison. The aggregate counters
cannot attribute a particular segment's delay to a specific queue.

## Did the warning change the trajectory?

The two-second request starts at 4.102 s on both SUMO grids. Compare each
braking run with the corresponding open-loop trajectory.

| SUMO step | First differing speed sample | Minimum clearance without request | With request |
| --- | ---: | ---: | ---: |
| 100 ms | 4.300 s | 9.852 m | 9.865 m |
| 50 ms | 4.200 s | 9.827 m | 9.843 m |

Clearance uses the eastbound car's front centre, a 4.5 by 1.8 m rectangle
and a 0.3 m pedestrian radius. The checker records sampled overlap separately.
Even the unbraked car slows behind the van and stays well clear of the walker.
The finer step changes the first observed speed response and the sampled
clearance. Neither comparison establishes that braking prevented a collision.

The [implementation plan](../../../plan/pending/multi-object-perception.md)
maps the selection and representation choices to ETSI TS 103 324 V2.1.1.
Reports are unsigned. The fixed delivery faults, association gates, warning
window and single brake request are experiment policies.
