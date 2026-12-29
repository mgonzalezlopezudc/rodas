# Crossing prediction and the brake command path

**All 62 release runs passed the checks, and all 35 debug rows matched release field for field.** The study includes a
near-miss route where braking led to sampled contact. In the
[interactive comparison](../../../../showcases/automotive/prediction/index.html)
select NearMiss seed 17 and seek to 5.52 s. The [study](../../../../examples/automotive/prediction/)
explains how the car's rear corner came to occupy the pedestrian's path.
The [full table](comparison.csv) keeps every scheduled run, including
the buffered sensitivity cases.

## What was independently reviewed

On 29 December 2026 a fresh reviewer derived the observations and failure
conditions of [the checker](../../../../examples/automotive/check_prediction.py)
before reading claims `prediction-1` through `prediction-5`. Inputs were the
working snapshot based on `2784c920`, the study launcher, campaign,
resilience, intersection and ACF helpers, scenario configuration and
route inputs, and the preceding policy and road notes. The reviewer
received no implementation or run outputs. The [review register](../../../quality/reviews.csv)
identifies the checker and claim fingerprint. All five are model regressions.

| Question | Failure example | What can still pass |
| --- | --- | --- |
| Can the controller recognize a second encounter? | In Repeat, a single swept intervention, clearance of 4 m or less, or a missing second logged conflict fails. In Diverging the Kalman run must reach sampled contact and the swept run must avoid it with one intervention. | A missed Oblique conflict with no warning can pass. Neither the sampled clearance nor the interval checks establish continuous collision detection. |
| Is the first warning consistent with the estimate? | A first logged swept conflict at a different picosecond from the first positive risk fails. Slick and DelayedRamp check the first predictor and actuator estimates against the same analytical distance. | The checker does not require the two estimates at the same instant or constrain the complete deceleration trajectory. |
| Does reporting change under contention? | The submission counts must decrease from Refresh to Risk to TrafficAware to Deadline. Motion and Deadline must match. | The observed counts and the first priority message cannot establish the choice made for every transmitted object. |
| Who reports in the corridor? | Missing accepted station 100, 101 or 103 in either urban run fails. Only Busy may have the eastbound flow marker, which must be present there. | These are log observations. They cannot establish association quality or isolate traffic demand from radio load. |
| How do command faults change braking? | The first backup-path intervention must fall between 3.44 and 3.45 s under primary failure, while the single-path case first brakes between 4.6 and 4.7 s. | A timing window cannot identify the actual delivery path. Equal authentication and profile timestamps cannot identify a command by themselves. |

The non-urban, non-fault checks use the resilience helper's generic
snapshot, CAN and serial comparisons. Its caller supplies a full run name,
so timing branches that require bare intersection case names do not run.
The fault cases have a separate protected payload and only use the selected
event comparisons. The urban cases check the sources and traffic marker
without applying a straight-road clearance formula.

## Execution evidence

The runs used OMNeT++ 6.5.0, SUMO 1.25.0 and extended INET staged tree
`a89dc9f21ee31a6dc6c08a23764506a74545fb8c`. See the [source hashes](inputs.sha256)
and [build identities](builds.json). The latter record the binaries
actually used. A Git base revision alone cannot identify uncommitted changes.
The run directories also retain a per-run command and elapsed time.
The 16 existing resilience release cases passed and every field of those
rows matched the [previous table](../18/comparison.csv).

The 35-run matrix comprises five repeated crossings, four seed-12 noisy
approaches, six angled approaches, two braking limits, five radio schedules,
two urban runs and eleven command-path configurations. The extended release
matrix adds twenty approaches on seeds 13–17, six buffered near misses and
one simultaneous crossing. Sender comparisons use the timestamped remote
Sensor, Detection and Encoded records. Matching them does not require
identical radio delivery or identical local visibility after braking.

The table reports times relative to simulation start. Speed at contact
is the first sampled value with signed clearance at or below zero.
Jerk comes from second differences of the logged speed at 20 ms intervals.
It includes controller transitions, simulator updates and rounding.
`submitted` counts roadside CPM segment submissions. `reports` counts
accepted remote objects. `margin_m` is the first logged conflict's
longitudinal stopping margin. Empty cells indicate an absent event or a
quantity outside that scenario's measurement scope.

Five changes to isolated copies of the release traces were each rejected
by the corresponding per-run check.

| Altered case | Change |
| --- | --- |
| Repeat, swept | End the first logged pedestrian interval at 1.2 s, before the longitudinal interval starts at 1.995 s. |
| Slick | Change the first conflict's stopping estimate from 28.4704 to 18.4704 m. |
| UrbanQuiet | Relabel accepted reports from station 103 as 100. |
| Risk | Substitute the deadline scheme name in the first priority message. |
| BrakeCounterRepeat | Replace the repeated Profile 5 result code 2 with 0. |

Separate local probes checked a rounded corner with overlapping axis
projections, a stationary contact, a 90° rotation, a point outside the
horizon, an inflated uncertainty radius and stopping during the initial
jerk ramp. Invalid friction, a horizon beyond 60 s and a periodic sender
with priority enabled each failed during initialization. These probes
supplement the five registered regressions.

The new workflow preserves the stock jobs and selects an additional
extended release comparison on relevant pull requests. Scheduled runs
use the full list. The workflow parsed locally and passed actionlint
1.7.9 after expanding existing YAML aliases. Hosted execution remains
unverified.

## Reproduce the comparisons

Follow the [study instructions](../../../../examples/automotive/prediction/README.md#reproduce-the-study)
and run `sha256sum -c tests/reports/black-box/19/inputs.sha256` from the
repository root. Both campaigns reopened with their original manifests.
During parallel debug execution two workers launched redundant copies of
Risk and Deadline. Those extra processes were stopped after the first
copies finished. Only complete, published runs entered the comparison.
The 35-run resume succeeded and the checker reread each recorded run. Older campaigns with different manifests need a new directory.
The launcher fingerprints RODAS, the INET library, the simulation kernel,
the selected scenario inputs and shared Python helpers. The report checker
writes its own hash alongside the analysis. External packages and the whole
host environment are outside this comparison.

The main Deadline run made no priority request. To exercise the same rule
with a longer lead, run this separate control under the extended release
environment. The 800 ms value was chosen after observing the main comparison.

```bash
dest=$(mktemp -d "$PWD/out/deadline-XXXXXXXX")
(cd examples/automotive/prediction && rodas --release -u Cmdenv -c Deadline -r 0 \
    '--*.car.perception.policyMode="swept"' '--*.roadside.perception.reportDeadline=800ms' \
    "--result-dir=$dest" >"$dest/run.log" 2>&1)
grep -m1 '|Priority deadline ' "$dest/run.log"
```

The first priority request occurred at 2.901 s with 7.78889 m margin.
The 50 submissions left the first brake time at 3.20045159 s and minimum
clearance at 1.576589 m. This extra run is excluded from the 62-row table.
