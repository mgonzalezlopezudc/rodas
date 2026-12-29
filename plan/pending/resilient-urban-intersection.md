# Phase 6 · Resilient braking at a signalized urban intersection

Can the car keep braking while a pedestrian is hidden, release the brake when the
crossing clears and intervene again if a second pedestrian appears? How often does
the same policy brake on an approach where the car and walker would have passed
clear of each other?

Extend the [Phase 5 crossing](cooperative-emergency-braking.md) in six stages. Keep
the decision in the approaching car. The roadside station and oncoming observer
supply observations, while the in-vehicle network carries the car's own command to
its actuator. The [intersection
configurations](../../examples/automotive/intersection/omnetpp.ini) inherit [the
onboard and radio settings](../../examples/automotive/emergency/omnetpp.ini). Treat
the fault magnitudes, timing budgets and decision thresholds as experimental
choices. The design supports comparisons within this scene and cannot establish a
road safety guarantee.

See the [measured comparison](../../examples/automotive/intersection/README.md)
and [verification report](../../tests/reports/black-box/17/README.md) for
the observed outcomes and the limits of these controls.

## 6.1 Renew a decision while the conflict persists

Start with the same approach and compare a single request with a sequence of
short-lived requests. Have
[perception](../../src/rodas/applications/its/MultiObjectPerception.cc) reassess
the projected tracks at each completed traffic step and as reports arrive. Emit a
positive decision on entry and refresh it while risk persists. When the last
conflict clears or its evidence ages out, emit a withdrawal. Distinguish these
reasons in the analysis because losing sight of a pedestrian does not establish
that the lane is clear.

Braking changes the car's predicted arrival time. For example, a stopped car could
appear to have no conflict even while the pedestrian is walking directly in front
of it. Retain the active northbound track until it passes the configured clearance
margin beyond the lane centre or expires. As the car moves off, allow for
acceleration up to the approach speed limit when predicting its next arrival. These
rules depend on the direction and geometry of this crossing.

Trace each [numbered
request](../../src/rodas/applications/automotive/vehicle/BrakeCanApp.cc) through
both CAN buses and the Ethernet gateway to the
[actuator](../../src/rodas/applications/automotive/vehicle/BrakeActuator.cc). In
`Urban`, the 200 ms refresh interval leaves room for more than one update within
the 700 ms request lifetime. Use `RenewLost` to drop the first request. Check that
a renewal can replace a pending target without restarting the mechanical delay,
that cancellation can release a pending or active request and that loss of renewals
eventually lets the request expire. In `ValidityGap`, compare the 150 ms lifetime
with both the 200 ms refresh interval and the 290 ms actuator delay. Check expiry
again when the actuator is due to start.

Use `Restart` to interrupt the onboard processor during verification. Establish
from the trace that the onboard verifier was servicing a command when interrupted.
After restart, identify the first fresh request accepted and measure the gap in
braking, if any. Use `SlowCpu` as the uninterrupted control at the same processor
speed. The 3 ms verification setting alone exceeds the 2 ms command budget, so a
comparison with the 80 µs baseline changes two factors. A later successful renewal
must have its own serial number, so it cannot hide loss of the original request.

## 6.2 Establish which trajectories conflict

Use the [signalized SUMO junction](../../examples/automotive/intersection/scene.md)
with the van in its bay, a moving observer, cross traffic and two cyclists. The car
approaches on green. The walking path crosses its lane before the stop line on an
independent edge. The non-interacting pedestrian model lets the car and walker pass
through each other, so determine contact from their positions on the 20 ms traffic
grid. Keep the unbraked trajectory for each route as a reference.

| Route | Question for the coupled run |
| --- | --- |
| [Crossing](../../examples/automotive/intersection/crossing.sumocfg) | Does an early warning change the minimum separation from the hidden walker? |
| [Clear](../../examples/automotive/intersection/clear.sumocfg) | Does a later walker provoke a warning or unnecessary speed reduction? |
| [Repeat](../../examples/automotive/intersection/repeat.sumocfg) | After the first release, can the car detect a second conflict and brake again? |

Compare `Repeat` with `FirstOnly`, whose single command lasts 3.05 s. The lifetime
changes along with the renewal policy. The first stop changes when the car reaches
the second pedestrian. Score each walker separately and inspect the speed between
interventions. A single uninterrupted stop and two distinct decisions can yield
similar minimum clearance, but only the latter demonstrates recovery and renewed
intervention.

## 6.3 Separate position error from missing evidence

Perturb the north coordinate in the sender's advertised reference position by a
fixed bias plus drift rate times simulation time. Leave the measured object offsets
relative to the physical station and preserve SUMO coordinates for scoring. During
a fix outage suppress submissions from that sender, then track the last usable
observation, expiry and first accepted fresh fix. Use `Bias` (+0.7 m), `Drift`
(+0.18 m/s) and `Outage` (from 2.7 s up to but excluding 5 s) to isolate these
effects on the roadside fix.

Compare two responses using the [perception
parameters](../../src/rodas/applications/its/MultiObjectPerception.ned). A distance
allowance widens the permitted arrival-time difference by the allowance divided by
pedestrian speed. At 1.4 m/s, the 0.5 m allowance in `Margin` adds about 357 ms to
the 300 ms tolerance in `Bias`. This example illustrates the rule for a moving
pedestrian and implies no statistical confidence level. Compare `Dual` with
`Agreement`, which requires two distinct stations in an unambiguous [associated
group](../../src/rodas/applications/its/CrossingTracks.cc) to start an
intervention. Local observations can contribute. Check whether waiting for
corroboration loses a warning during occlusion and whether a wider window increases
alarms on the clear approach. Two observers can share a bias, so agreement alone
cannot establish accuracy.

## 6.4 Measure the cost of checking signed reports

Compare unsigned delivery with the [signed CPM
profile](../../examples/automotive/intersection/trust.md) using the same
observations. Each Collective Perception Message (CPM) segment adds 184 bytes for
its certificate and signature. Account for extra segments when the remaining
1,210-byte payload limit binds. Measure the submitted bytes, queue drops,
completion times, signature outcomes and observation age at consumption. The
bounded receiver queue includes the report in service. Use `Signed` as the single-sender
reference. To isolate the effect of increasing service time from 2 ms to 320 ms,
compare `SignedDual` with `Queued`. Both have two senders and two queue places.
The configured service time models simulated delay and cannot benchmark the host's
cryptographic library.

Use `Corrupt`, `ExpiredCertificate` and `WrongStation` to distinguish an altered
signature, an expired certificate and a correctly signed report naming a different
station. Isolate other reporters when attributing a warning to one sender. A report
that passes the [credential checks](../../src/rodas/applications/its/CpmTrust.h)
still has to survive decoding, freshness and duplicate checks. The keys are public
fixtures and the envelope is experimental. This comparison makes no ETSI security
conformance claim.

## 6.5 Separate channel contention from resource selection

First add competing Cooperative Awareness Messages (CAMs) and Decentralized
Environmental Notification Messages (DENMs) on ITS-G5. Compare the quiet and dense
cases with the same CPM generation policy. In
[UrbanJunction](../../examples/automotive/intersection/UrbanJunction.ned),
`Traffic` enables 16 CAM sources. `Congested` adds staggered DENM bursts near 2.8 s
with a 10 ms repetition interval over 600 ms. `Unregulated` disables decentralized
congestion control under the same offered demand. Record the number of
transmitters, offered traffic, CPM submissions, received reports and gaps between
useful observations. Distinguish application submissions from frames that actually
occupy the channel. Keep the background notifications outside the car's braking
decision.

For the radio comparison, use a separate periodic unsigned CPM source. Match
roadside generation times and encoded payloads on ITS-G5 (`Periodic`) and the
[experimental sidelink
pool](../../src/rodas/applications/automotive/sidelink/SidelinkPool.cc) (`Mode2`)
before interpreting delivery differences. The pool accepts one aligned release per
station every 100 ms and at most 128 bytes per packet. The signed envelope alone
exceeds that limit. Compare an uncontested reservation with the competing observer
in `Contended` and `Separated`. Only the roadside CPMs can reach the car through
this pool. Trace chosen resources, overlaps and delivery times.

The [NR-V2X Mode 2 study](../../examples/automotive/sidelink/README.md) explains
the slot and visibility assumptions. Direct pool delivery bypasses BTP and
GeoNetworking and has no calibrated NR physical layer. A matched application stream
allows a comparison of these delivery mechanisms, while the dense ITS-G5 experiment
addresses a different question about offered load.

## 6.6 Pair outcomes by seed and explain the first divergence

Run four conditions for each OMNeT++ seed set from 0 through 5, keeping SUMO seed
42. Each of the 24 runs uses roadside position noise with a standard deviation of
0.4 m per axis and a 30% miss probability per visible target. Within each route,
change only the travel allowance in the car's decision rule. Verify that the paired
roadside samples and misses match before attributing a difference to that rule. The
car's trajectory and its local view can diverge once braking begins.

| Encounter | No additional allowance | Extra 0.5 m | Primary comparison |
| --- | --- | --- | --- |
| Crossing | `Sensor` | `Cautious` | Change in minimum clearance and sampled contact |
| Clear approach | `SensorClear` | `CautiousClear` | Additional warnings and unnecessary brake applications |

Use the [Phase 5 clearance
definition](../../examples/automotive/emergency/README.md). At each traffic step,
find the shortest distance from the pedestrian centre to the closed 4.5 × 1.8 m
vehicle rectangle and subtract 0.30 m for the pedestrian radius. Take the minimum
over the encounter. Zero or less counts as sampled contact. This differs from the
point distance in the [geometry
notes](../../examples/automotive/intersection/scene.md) by the pedestrian radius.
It cannot exclude contact between samples or estimate impact severity. Report the
six within-route differences in metres, with positive values indicating greater
clearance under the added allowance. Count encounters with contact, alarms and
actual interventions separately. A seed supplies one pair per route. Counting each
renewal as a new encounter would overstate the evidence.

Keep three clocks separate when interpreting a loss. Observation age runs from
measurement through report acceptance, with 500 ms still eligible. The 2 ms onboard
budget runs from command admission through sink acceptance, including processor
service. Match by serial number, count missing commands as misses after the
deadline and retain late acceptances separately. A timely acceptance still leaves
the 200 ms actuator delay and braking travel. Record the first speed change,
release and residual clearance, and flag incomplete observation windows rather than
assigning a successful outcome.

Publish the configuration and seed table alongside the traces, software versions,
reproduction commands and exclusions. In a synchronized replay, follow a roadside
sample through transmission, verification, decision, command acceptance and
physical response. Show the unbraked trajectory for context and mark unavailable
events explicitly. Use the scene replay to identify the reporting stations and
traffic signal, then follow the onboard path in the Qtenv recording. Label any interpolated motion and distinguish
it from the sampled positions used to score clearance. Six paired seeds probe
sensitivity to these inputs and cannot estimate the population frequency of rare
failures.
