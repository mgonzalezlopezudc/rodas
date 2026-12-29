# Phase 5 · End-to-end cooperative emergency braking

When a van hides a pedestrian, does sharing observations give the approaching
car enough time to brake? Separate the time gained through perception from
the time spent delivering a command and changing speed. Judge the intervention
against the same approach without braking, including encounters in which a
warning would be unnecessary.

The [emergency network](../../examples/automotive/emergency/CooperativeBraking.ned)
connects [Phase 4 perception](multi-object-perception.md) to the
[zonal vehicle](../../examples/automotive/vehicle/README.md). The car decides
whether to brake. A roadside station can supply an observation but cannot
issue a brake command. Keep the existing examples as independent controls.
All configuration names below refer to the [crossing study](../../examples/automotive/emergency/omnetpp.ini).

The [implemented study](../../examples/automotive/emergency/README.md)
and [verification report](../../tests/reports/black-box/16/README.md)
give the results and limits for the six stages below.

[Phase 6](resilient-urban-intersection.md) extends the comparison to
repeated hazards and interrupted verification at a signalized junction.

## 5.1 Establish the collision course and the near miss

Use the [scene geometry and trajectories](../../examples/automotive/emergency/scene.md)
to classify each encounter before considering warnings. The road and footpath
cross without a shared SUMO junction so that automatic yielding cannot
conceal a missed intervention. Track a 4.5 × 1.8 m rectangle extending back
from the car's front bumper and a 0.3 m disk around the pedestrian. Measure
the shortest distance from the pedestrian centre to the rectangle, subtract
the radius and record contact separately.

Require sampled contact in the unbraked `Reference` and positive clearance
on the unbraked paths for `Near` and `Clear`. Score warnings in the latter
two as false alarms under this definition. Check the 10 ms crossing against
`Fine` (5 ms) and `Coarse` (100 ms), using each grid's own unbraked trajectory.
The car enters at the first step, so comparing positions across grids at
the same time also measures insertion delay. Samples can miss contact
between steps. The scene omits impact dynamics and evasive pedestrian motion.

## 5.2 Separate braking dynamics from command delivery

Use `Direct` to send the same decision straight to the
[brake controller](../../src/rodas/applications/automotive/vehicle/BrakeActuator.cc).
Bypassing the processors and network preserves the actuator delay and the
SUMO dynamics. At acceptance plus 200 ms, sample the current speed and
request a cap for the next 10 ms interval. Reduce the cap by 0.045 m/s
per interval for a requested 4.5 m/s², stopping at zero. SUMO applies its
own acceleration limits and step timing.

Record acceptance, first cap, first speed below the matched reference and
minimum sampled clearance. Require no command-induced speed change before
the cap. Compare `Late` (1.1 s delay) and `Weak` (2 m/s²) separately with
`Cooperative`. In `ExpirePending`, the 150 ms lifetime must prevent a cap
even if verification succeeds. Mark an expiry beyond the 8 s run as
unobserved.

## 5.3 Turn a perception decision into one CAN command

Compare `Local` with `Cooperative` to isolate the roadside contribution.
`Moving` adds a second reporting station, while `MovingOnly` disables the
roadside sensor and retains the car's sensor. The
[receiver](../../src/rodas/applications/its/MultiObjectPerception.cc)
projects eligible tracks toward (55, 58.4) m. Require a projected lateral
miss of at most 2 m and two positive arrival times within 2 s of now and
300 ms of each other. These are scenario choices. The visibility model
approximates the van with a 3 m radius.

Trace each contributing observation by station, object and measurement time
through reception and prediction. Apply the 500 ms age limit at the receiver.
With perception's own speed request disabled, the first risk must produce
one [snapshot](../../src/rodas/applications/automotive/vehicle/BrakeCanApp.cc).
Freeze serial 1, generation time rounded down to milliseconds, 5 s validity
and deceleration before processing. Later reports must neither duplicate
the request nor extend its lifetime. Leave renewal and cancellation across
multiple encounters for a separate experiment.

## 5.4 Follow the authenticated command through both zones

In `Cooperative`, allow 50 µs for generation. Follow CAN FD identifier
`0x100` through the talker, the shared 100 Mbit/s Ethernet uplink, the
listener and the second CAN bus to the 80 µs verifier. Reconcile both CAN
captures with the encapsulated record and independently verify the eight
snapshot bytes, freshness byte and three-byte tag. Each bus acknowledges
locally, so require evidence of destination receipt and verification.

Use the [protocol mapping](automotive-network-extensions.md) for ETSI
TS 103 324 V2.1.1 Collective Perception Messages and IEEE 1722-2025 AVTP
Control Format (ACF), the [ISO 11898-1:2024 model](can-bus-improvements.md)
for CAN FD, and the [AUTOSAR R24-11 SecOC input order](../../examples/automotive/authentication/README.md#reconstruct-the-source-capture)
for onboard authentication. The public experiment key and unsigned ITS-G5
reports leave the observation source unauthenticated. Score admission to
verification against the vehicle example's 2 ms budget, including equality
as on time. A late but valid command may still start the braking ramp.

## 5.5 Isolate congestion and failures

Keep the camera sending 1,200 bytes every 200 µs from 3 to 3.16 s.
`Loaded` adds a second flow sending the same payload every 110 µs from
3.09 to 3.11 s. Use the
[uplink configurations](../../examples/automotive/emergency/load.ini) and
[Ethernet model scope](../../examples/automotive/backbone/README.md) to
distinguish waiting behind queued frames from waiting for a frame in service.

| Comparison | Evidence required |
| --- | --- |
| `Loaded`, `Policed`, `Scheduled`, `Preempted` | Reconcile offered, dropped and delivered packets per stream. Separate IEEE 802.1Q ingress metering from strict priority. For 802.1Qbu/802.3br preemption, locate the express frame between fragments. Priority and preemption use the simulated ACF packet name. |
| `Sleeping`, `SleepingLoaded`, `SleepingPoliced` | Pair each with its awake counterpart. Relate retries to the 500 µs wake interval and controller readiness. |
| `SleepingPoliced`, `Batched`, `Reserved` | Measure gateway residence against immediate forwarding, a 1,250 µs maximum and a 600 µs allowance after reserving 900 µs of 1,500 µs. |
| `SlowVerification`, `BadTag`, [`Interrupted`](../../examples/automotive/emergency/interrupt.ini) | Distinguish a 3 ms verification job from rejection and an interrupted job. Confirm the crash falls within verification and that neither invalid nor abandoned work actuates. |
| `Dense`, `Sparse`, `Processing` | Separate traffic from 12 background stations, 800 ms sensor sampling and 90 ms roadside processing. |
| `Segments`, `Lost`, `Delayed` | Identify the objects in segment two and distinguish omission from stale delivery. Fixed delivery isolates receiver behaviour from radio contention. |

## 5.6 Publish a reproducible study and interactive replay

Record revisions, build mode, dependencies, configuration overrides, seeds,
captures and native timestamps for each encounter. Compare debug and release
traces. Pair `Matched`, `Miss` (30% roadside misses), `Error` (0.4 m position
standard deviation per axis) and `Noise` (both) by seed sets 0–3 with SUMO
seed 42. Publish each pair, including missing warnings. Compute warning lead
to first unbraked contact only for detections and timing differences only
when both runs supply the event. Report missed conflicts, unnecessary
interventions and residual contact separately. For each braked trajectory,
compare minimum clearance with its unbraked counterpart even if the command
misses the network budget.

Let readers scrub synchronized road and packet views, inspect event times
and compare clearance with the unbraked trajectory. Label interpolation and
missing events. Require each displayed measurement to resolve to its run
and trace. Four matched seeds explore sensitivity on one scene. Estimating
rare failure rates or generalizing to fleets would require calibrated sensor
and actuator distributions, varied encounters and a larger independent sample.
