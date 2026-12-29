# Connected driving with two edge sites

A service can restart before it knows enough to advise a car. In the platoon
below, the move between edge hosts took 150 ms in both runs. The rear car
began slowing half a second earlier when the second host inherited the
leader's recent motion. The comparison depends on what the cars report
during the move and how long each measurement remains useful.

Follow the [integration setup](../../README.md) and run from the repository root.

```sh
cd integrations/simu5g/examples/braking
python3 driving.py --jobs 2
# A smaller paired comparison with additional OMNeT++ seeds
python3 driving.py --cases DrivingMigration DrivingCold --seeds 0 1 2
```

[driving.py](driving.py) prints a new directory under `out/` with a
`summary.csv` and one subdirectory per case and seed. Each subdirectory
contains the simulation log, application vectors in `events.csv`, SUMO
floating-car data in `positions.xml` and the collision log. Empty time
fields indicate that the corresponding event was absent. The tables here
use OMNeT++ seed 0 and SUMO seed 42 with extended INET and Simu5G in release
mode. Treat the results as individual traces. The parameters in
[driving.ini](driving.ini) and [Driving.ned](../../src/rodas/cellular/Driving.ned)
are experimental choices.

## How to read the traces

The front, middle and rear SUMO vehicles carry UE 0, 2 and 1, respectively.
Every 100 ms an enabled client reports its own kinematics over UDP through
Simu5G's NR network to a multi-access edge computing (MEC) host. An observer
can send a second stream for a visible object. Each host processes one
report every 2 ms and admits six reports including the one in service.
The [driving application](../../src/rodas/cellular/Driving.cc) sends advice
back over NR. A car rejects late or reordered advice and withdraws its own
speed request when the oldest contributing measurement reaches 400 ms.
The age budget includes uplink, queueing, processing, migration and downlink.

In `controlMode`, 1 means predecessor guidance, 2 includes the leader, 3
requests a stop for predicted conflict and 4 requests yielding. Modes 0
and 5 withdraw any existing request, with 5 indicating that the vehicle
has priority in the agreed order. A timer can also withdraw control.
`speedCommand` and `controlReleased` record requests to SUMO, which retains
its car-following, acceleration and junction rules. The summary uses the
first **recorded decrease** in consecutive SUMO speeds for
`*_first_slow_s`. SUMO labels each 100 ms step by its start, while the
manager publishes the resulting sample at its end. Compare passage or
slowdown times within the SUMO trace and use OMNeT++ times for packet events.

## What survives a change of site?

The western host creates a session on the first report. In the migration
cases the session moves east when a processed leader report places the car
at or beyond x = 133 m. The source stops serving, discards pending work and updates the
directory that clients consult before each transmission. Reports reaching
the old site after cutover or the new one before activation are lost.
The checkpoint carries the latest track per stream and any outstanding
junction reservation. Observation times survive the transfer.

These four cases suppress leader reports from 1.2 s until 1.7 s to expose
the cost of reconstructing state. The migration starts at 1.010 s. The
first dual-source command after restart is measured at the rear car.

| Case | East active (s) | Fresh tracks restored | Service drops | First dual-source command after restart (s) | Rear first slows (SUMO s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `DrivingFixed` | — | — | 0 | — | 1.1 |
| `DrivingMigration` | 1.160 | 3 | 5 | 1.215 | 1.3 |
| `DrivingCold` | 1.160 | 0 | 5 | 1.717 | 1.8 |
| `DrivingSlow` | 1.660 | 0 | 15 | 1.817 | 1.9 |

The eastern host processed its first new leader report at 1.710 s in
`DrivingMigration`. Its earlier command used the checkpoint. The cold
restart discarded the checkpoint, while the 650 ms transfer in
`DrivingSlow` outlasted every saved measurement. A fixed service responded
earliest in this comparison.

Both Simu5G hosts have preinstalled workers. Placement changes once at
runtime for the live session, independently of radio handover. Directory
lookup is instantaneous and a dedicated simulation message carries the
checkpoint with a configurable delay. The model omits discovery traffic,
checkpoint serialization, compute resource allocation and orchestrator
signalling. The two sites share an intermediate UPF, so this experiment
isolates interruption and continuity without assuming a shorter route.

## Which car should a follower listen to?

On the straight road the leader brakes at 810 ms. The middle car follows
the leader, and the rear car follows the middle car. The cooperative
adaptive cruise control (CACC) calculation projects reported positions
to the decision time and aims for front-bumper spacing of 10 m plus
2.67 s of travel at the follower's speed. At 15 m/s this matches the
initial 50 m spacing. Dividing the spacing error by 2 s gives a speed
correction. The controller adds it to the predecessor's speed projected
0.35 s ahead using reported acceleration. When fresh leader data is
available to the rear car, it averages the two projected upstream speeds
before adding the correction.

| Case | Rear commands using both cars | Predecessor alone | Rear first slows (SUMO s) | Minimum rear speed (m/s) |
| --- | ---: | ---: | ---: | ---: |
| `DrivingPlatoon` | 28 | 0 | 1.1 | 12.94 |
| `DrivingPredecessor` | 0 | 28 | 1.4 | 12.32 |
| `DrivingDegraded` | 17 | 5 | 1.1 | 13.39 |
| `DrivingPlatoonSilent` | 0 | 0 | — | 15.00 |

In `DrivingDegraded` the leader goes silent at 1.2 s and the middle car at
1.7 s. The last dual-source request expires at 1.500 s. The rear car
receives predecessor-only guidance at 1.515 s, releases it at 2.000 s
and receives dual-source guidance again at 2.617 s after reporting resumes.
These 3 s traces demonstrate expiry and recovery. Evaluating string
stability would require longer platoons and a range of disturbances.

## Seeing around an obstruction

At the [signalized crossing](cooperation-crossing.rou.xml), the middle car
travels south while two observers approach from opposite directions.
Each sees out to 120 m unless its line of sight intersects a circular
obstruction of radius 12 m centered at (44, 79) m. This obstruction affects
sensing only, leaving the radio configuration unchanged. Object identity is
known, and deterministic x biases of +1 m at the front and −1 m at the rear
make the effect of averaging visible.

The edge service projects each fresh observation to a common time, averages
positions and velocities with equal weights, and uses the rear car's own
report to predict closest approach. A projected miss within 8 m in the next
5 s triggers a zero-speed request. In `DrivingFusion` the rear sight line
is blocked for the first 23 samples. At 0.212 s the front observer alone
gives x = 64.4 m. At 2.512 s both reports contribute and the opposing
biases cancel to give x = 63.4 m. The signal stops the crossing car, so a
predicted conflict does not establish that the trajectories would collide.

| Case | Rear observations blocked | Decisions with both observers | First rear stop request (s) | Minimum rear speed (m/s) |
| --- | ---: | ---: | ---: | ---: |
| `DrivingFusion` | 23 | 55 | 0.317 | 3.02 |
| `DrivingFusionLocal` | 21 | 0 | 2.317 | 5.95 |
| `DrivingFusionClear` | 0 | 78 | 0.337 | 3.02 |

The local case suppresses only the front sensor stream. The rear still
reports to the edge, and its later braking changes how long the object stays
hidden. Removing the obstruction increases the number of two-observer
decisions without changing the minimum rear speed here. Fixed opposing
biases illustrate fusion arithmetic. They say little about performance
under correlated measurement errors or uncertain object association.

## Sharing a junction

The final two experiments use separate, unsignalized SUMO networks. The
rear car approaches from the west on the main road. The middle car comes
from the north in the crossing and from the southwest on the merging ramp.
The front car is already well ahead and takes no part in coordination.
When both applicants have fresh reports, the host estimates arrival at
(100, 100) m. It uses distance along the approach axis at the crossing
and straight-line distance to the nominal merge point on the curved ramp.

If the first arrival is within 5 s and the predicted separation is under
2.5 s, the earlier arrival gets priority. The host retains this order as
new reports arrive. The other car receives a speed target equal to the
distance remaining to an 8 m buffer divided by the time to the first
arrival plus 2.5 s. The host releases the reservation once the selected
car clears the point by 8 m or the other car reaches the conflict point.
A car receiving no fresh guidance returns to ordinary SUMO behavior.

Both reservations select the main road at 1.110 s and end at 6.910 s.
The summary uses the first front-bumper sample at or beyond x = 100 m
for eastbound traffic and y = 100 m for southbound traffic. On the ramp
this is a reference line near the merge. It approximates the conflict
location because the SUMO lane curve ends at x = 102 m.

| Case | Main passes (SUMO s) | Side passes (SUMO s) | Side minimum speed (m/s) |
| --- | ---: | ---: | ---: |
| `DrivingCrossing` | 6.0 | 9.6 | 4.45 |
| `DrivingCrossingSilent` | 6.0 | 7.7 | 3.36 |
| `DrivingMerge` | 6.0 | 9.5 | 4.45 |
| `DrivingMergeSilent` | 6.0 | 7.2 | 5.40 |

Coordination increased the observed passage interval at a cost of 1.9 s
for the crossing car and 2.3 s for the merging car. The effect on minimum
speed depended on the road geometry. All 15 runs, including their controls,
recorded zero SUMO collisions. These observations cannot establish a safety
benefit. The policy assumes two known approaches and controls longitudinal
speed only. SUMO handles the ramp's lateral motion and right of way.

The two junctions ship as generated networks and editable node and edge
files. To regenerate them with the same options, run the following in this
directory with SUMO 1.25.0.

```sh
for road in driving-crossing driving-merge; do
    netconvert -n "$road.nod.xml" -e "$road.edg.xml" -o "$road.net.xml" \
        --offset.disable-normalization --no-turnarounds --write-metadata false
done
```
