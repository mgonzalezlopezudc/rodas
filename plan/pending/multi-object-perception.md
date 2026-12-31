# Multi-object cooperative perception at an obstructed crossing

**Implementation plan · 29 December 2026 · Baseline `50ad2dd6`**

Can a roadside station and a moving observer help a car recognize a
crossing pedestrian earlier without confusing that person with another
road user? Start with two pedestrians in one Collective Perception
Message (CPM). Put the person on the collision path second in the list,
then reverse the list. The car should reach the same decision both times.
This small experiment separates a receiver that considers every object
from one that happens to read the right entry.

This is Phase 4 of the development roadmap. It expands
[cooperative perception in the automotive extensions plan](automotive-network-extensions.md#3-cooperative-perception),
where the topic is numbered 3. Keep the existing experiments as controls.
Add the new behavior through opt-in configurations in the
[crossing example](../../examples/automotive/perception/). The six stages
below describe proposed work and acceptance criteria.

## Implementation results

[Phase 5](cooperative-emergency-braking.md) now connects these observations
to an authenticated brake command and measures clearance at the crossing.

The [opt-in comparison](../../examples/automotive/perception/multi.md)
now exercises all six stages. The [review and measured results](../../tests/reports/black-box/15/README.md)
cover 46 runs per mode. The following sections preserve the starting
point and intended acceptance criteria. The implemented comparisons
have several limits.

- The sender uses perfect local association while detections continue.
  The cyclist and parked car are scripted targets. ID availability after
  60 s is checked with a controlled clock, while stations retain fixed
  identities throughout the driving scene.
- The receiver assesses individual observations on arrival and evaluates
  each segment independently. The controlled fault runs use direct delivery
  of encoded bytes. The live radio comparison measures aggregate activity
  under light background traffic.
- The three-second scoring window is retrospective and keyed to the
  walker's lane entry. No reference trajectory demonstrated an impending
  collision. A prospective safety evaluation, calibrated sensors and
  authenticated delivery remain open.

## What already works

The [crossing application](../../src/rodas/applications/its/PedestrianExperiment.cc)
samples one named pedestrian, sends object 1 and accepts only single-segment,
single-object reports for that pedestrian. Its receiver retains one observation
per station and starts with the freshest observation across all stations.
Removing the single-object restriction alone would still allow one person to
overwrite another.

The [CPM service](../../src/rodas/applications/its/CpmService.cc) already
selects a cyclist and a car in Salzburg. The [codec](../../src/rodas/applications/its/CpmCodec.h)
represents lists of objects, and its [implementation](../../src/rodas/applications/its/CpmCodec.cc)
includes selection, packing and history keyed by station and object. Reuse
these operations. Keep transport and SUMO access in their existing modules
so the selection and association rules can also run on recorded observations.

Keep the new crossing path behind a separate configuration in
[`cpm.ini`](../../examples/automotive/perception/cpm.ini). In the first
change, let the sender build a vector of measured objects, and let the
receiver validate all entries before evaluating the report once. Replace
the single `track` and station-only observation cache in the opt-in path.
Extract selection into a shared helper when the crossing and Salzburg
inputs can produce the same decisions. Keep the existing private packet
layout and the original sender's refresh schedule unchanged.

Before changing behavior, reproduce the [published controls](../../examples/automotive/perception/README.md)
with the [extended build](../../COMPATIBILITY.md), Pycrate 0.8.1 and the
[six pinned schema files](../../_scripts/extension-asn.sha256). From the
repository root, with the environment loaded and both modes built, run

```bash
manifest="$PWD/_scripts/extension-asn.sha256"
(cd ../rodas-standards/source/etsi && sha256sum -c "$manifest")
python3 examples/automotive/perception/check.py
for mode in release debug; do
    MODE="$mode" tests/run-test tests/unit/CpmCodec_1.test
    python3 examples/automotive/perception/check_cpm.py ../rodas-standards/source/etsi --mode "$mode"
done
```

On 29 December 2026 the codec fixture passed locally in both modes.
The debug decoder run matched the previously recorded release counts
and warning times across all five configurations. These checks cover
the original one-pedestrian scenario and the codec fixture.

Preserve the 24 reports each in `Moving`, `Shifted` and `RoadsideCpm`, 48
in `Combined` and zero in `Blocked`. Keep the private packet controls
separate. In Salzburg, decision ages of 250 and 251 ms give opposite
warning outcomes. The crossing application has its own 500 ms age limit.
A change to either clock must be visible even when the warning count agrees.

## What crosses each interface

Use [ETSI TS 103 324 V2.1.1](https://www.etsi.org/deliver/etsi_ts/103300_103399/103324/02.01.01_60/ts_103324v020101p.pdf)
for the facilities service and its Annex A modules with
[CDD V2.1.1](https://forge.etsi.org/rep/ITS/asn1/cdd_ts102894_2/-/raw/v2.1.1/ETSI-ITS-CDD.asn)
for the wire types. Record which decisions implement a requirement,
adopt an Annex F recommendation or express a RODAS experiment policy.

| Producer | Information passed downstream | Ownership boundary |
| --- | --- | --- |
| Sensor | Observation time, availability time, measured centre and velocity in scene coordinates, class and uncertainty | Only sensing and offline scoring can read other actors' SUMO identities and true poses. |
| Sender tracker | Station-local ID, last measured state, quality and inclusion history | Assign IDs from sensor tracks. Preserve a fixed scene frame for motion comparisons. |
| CPM encoder | Station, generation time, reference pose, object count, selected states and segment metadata | Convert to wire units on a copy. Keep a measurement time per object even when the frame has a common origin. |
| Receiver | Validated observations keyed by station and local ID | Deduplicate measurements before associating tracks across stations. Never pass ground-truth labels to the predictor. |
| Predictor | Conflict candidate, contributing observations, decision time and requested action | Keep the requested action distinct from the first observed change in motion. |

For example, a stationary object lies 30 m east of the scene origin. The
observer moves from 10 m at measurement to 12 m at generation, 103 ms
later. Send an east offset of 1,800 cm and a measurement delta of −103 ms.
The receiver recovers 30 m and the original measurement time. Comparing
successive offsets directly would make the stationary object appear to move.
This example assumes aligned east and north axes. Check both axes and a
rotated vehicle separately, including the distinction between the vehicle
reference point and an object's centre (§§7.1.8.1–2).

## 4.1 Carry several objects through one report

Add a deterministic scene with two walkers, a cyclist and a stationary
vehicle. Begin with scripted detections and enough payload space for the
whole report. Represent the time of each observation explicitly, since
the current `SensorFrame.measured` is shared. Feed the same measured states
to local processing and CPM generation. Extend the
[independent decoder check](../../examples/automotive/perception/check_cpm.py)
to enumerate objects by ID and compare their class, time, position and
velocity with the scripted inputs. Check counts separately. Under §7.1.8.1,
four perceived objects can produce a list with only two selected entries.

Use the §6.1.2.3 inclusion rules with `ObjectInclusionConfig=1`. Retain
the quality threshold of 3 and test 3 versus 4. Stagger the first reports
of a pedestrian and cyclist by 200 ms. At 499 ms after the older report,
neither is due for group refresh. At 500 ms include both eligible Type-A
tracks, adopting the recommended half-interval refresh for a 1 s maximum.
Use controlled evaluation times for the boundary probes. For the Type-B
vehicle, change only observer pose and require unchanged displacement
and utility contributions at the same evaluation time.

**Exit check.** Decode every emitted object independently. Reverse list
order and require the same accepted object set and conflict candidate.
Remove the conflicting pedestrian and require no warning in this scene.
Keep the deterministic IDs confined to fixtures.

## 4.2 Keep identity and freshness separate

Use one sender tracker per station. Follow §7.1.8.2 for random allocation
from available 16-bit IDs and continuity while a track persists. Use a
dedicated seeded random stream and the Annex F retention value of 60 s
after last use. Test an allocator with a controllable clock immediately
before and at eligibility. Eligibility permits reuse without requiring a
random draw to select that ID. A station pseudonym change must replace
active IDs if that feature is enabled. Keep the initial study on fixed
station identities.

At reception, reuse `ObservationHistory::filter` for validated objects.
Validate fields before advancing history so a malformed newer record
cannot suppress a valid update. Keep its report-age and duplicate rules
separate from the predictor's measurement-age limit. Expire live tracks
even when no further packets arrive. A reappearing ID after expiry starts
without the previous track's velocity or association.

**Exit check.** Deliver an older update after a newer one, duplicate a
measurement, inject a future timestamp and send two different IDs at the
same report time. Only fresh observations should advance their own tracks.
At the crossing, accept exactly 500 ms of age and reject the next tick.
Replay `MidBlock` and verify the last usable time independently of a brake
request already in progress.

## 4.3 Associate observations across stations

Project each usable observation to a common decision time using its measured
velocity. Run three policies on identical inputs. The first keeps sources
separate. The second chooses the freshest member of each unambiguous
match, while the third averages the projected states of matched tracks.
Begin with the existing 3 m and 2 m/s gates as sensitivity choices. Require compatible classes and mutual
unique candidates across sources. Leave competing matches separate and
record ambiguity. Never merge two tracks from one station through an
intermediate observation.

**Exit check.** Two stations observing one walker under different IDs
should produce one matched track. Equal numeric IDs at different stations
must stay separate when their positions disagree. Add a second nearby
walker so both matches are plausible, permute arrival order at a fixed
decision time and verify that no arbitrary pairing survives. Count false
merges and duplicate tracks against offline truth, including cases with
no warning.

## 4.4 Introduce visibility and sensor error

Preserve the existing 70 m range, circular van obstruction and ideal
measurements as a control. Add field of view, processing delay, position
noise and missed detections one at a time. Start with a synthetic sweep
of 0, 0.25 and 1 m standard deviation per horizontal axis and independent
miss probabilities of 0, 0.1 and 0.3. These levels probe the association
gate and have no hardware calibration. Separate sensor and radio random
streams and replay the same draws by source, target and sample across
policies. Keep target identity inside the sensor and scoring harness.

**Exit check.** Reproduce the ideal trace at zero error. Test targets on
either side of the viewing boundary and a van entering and leaving the
line of sight. With every sensor blocked from startup, require zero
detections and zero warnings. A missed sample must never refresh an old
measurement. Report attempted samples, visible targets, detections and
usable estimates separately.

## 4.5 Deliver segmented reports under load

Use the object utility scheme in §§6.1.3.1–2 and segment metadata in
§7.1.3. Order selected objects by descending utility and use local ID to
break ties reproducibly. Call `assemble` with the encoded payload budget.
Keep sensor information in the first segment and advance inclusion history
only after successful assembly. Compare the actual encoded size with the
budget, including segmentation overhead.

For a reproducible loss experiment, generate three segments with the
conflicting walker only in segment two. Deliver segments three and one
first. Compare withholding segment two with delivering it just before
expiry, exactly at expiry and one tick later. Use measurement time to
derive these deadlines even when the segments arrive out of order.

Start with fixed delivery. For the proposed receiver policy, process valid
objects as their segments arrive. A missing sibling leaves its objects
unavailable and must never erase the rest. Delay one segment past the age
limit, drop another, duplicate a third and reverse arrival order. Then
repeat over ITS-G5 with background traffic and congestion control. Record
generation, stack submission, radio transmission and reception separately.

**Exit check.** Retain the [codec boundaries](../../tests/unit/CpmCodec_1.test)
for exact fit, eight segments and failure on a ninth. Independently decode
each segment and reconcile the union of IDs with the selected set before
loss. After loss, require the expected surviving IDs and decision ages.
A duplicate must not trigger another action. Record channel busy time as
a fraction of the observation window alongside the load offered.

## 4.6 Measure warning quality and vehicle response

Evaluate all candidates against the same conflict point. Hold the car's
local sensor enabled while adding the roadside station, moving observer
or both. Run a crossing, a late arrival and a non-crossing parallel path.
Define conflict windows from the scripted unbraked trajectories before
running the predictor. Score the first valid warning per encounter, missed
conflicts and warnings outside those windows. Keep the initial single
two-second speed request. Run independent encounters before introducing
renewal or withdrawal of simultaneous brake requests.

First replay fixed trajectories so different warnings cannot change later
observations. Then close the loop through SUMO, retaining identical starting
conditions and allowing paths to diverge. Measure warning lead time to the
reference conflict, command time, first changed speed sample and minimum
sampled separation between actor footprints. Define footprint dimensions
and reference points in the scenario, and record overlap separately.
Compare the existing 100 ms and 50 ms steps. Sampled clearance alone cannot
exclude an overlap between samples.

**Exit check.** Publish per-encounter traces and paired differences by seed.
Report warning lead time only for paired detections, alongside the number
missed by either policy. Report false alarms per non-conflict encounter
and show whether the ordering changes at the finer step. A warning or
speed request alone cannot establish that a collision was avoided.

## Evidence required for each stage

Follow the [shared experiment conventions](automotive-network-extensions.md#conventions-for-every-phase).
Record the build revisions, schema hashes, configuration, seed streams,
sample grid and observation window. Link each sensor sample to the selected
record, segment, receiving track and decision with run-local trace IDs
outside the wire format. Account for suppression, loss, late delivery and
unresolved observations separately. Stop generation early enough to observe
the last expiry and brake release.

For each stage, add one deterministic positive case and a control that
would fail under a specific defect. Challenge the checker by changing an
observation, such as swapping two object times or removing a surviving
segment. Verify the affected fixtures in debug and release, follow the
[independent review procedure](../../tests/quality/README.md#review-a-change)
and retain the earlier controls. Add the new comparisons to extended CI
as they become executable. Keep unsigned delivery, simulated sensors and
the application-specific risk rule explicit in every result.
