# Review 61 · Replay, braking and CAN regression checks

Six independently reviewed test files cover fourteen model regressions.
The checks use recorded values and explicit error cases. They set no
execution-time threshold. The [claim register](../../../quality/claims.csv)
describes the observations, and the [review records](../../../quality/reviews.csv)
identify the source and claim fingerprints.

All 234 native fixtures in the initial working tree passed using the
extended release build. The first batch ran 72 fixtures covering CAN,
ISO-TP and selected SUMO controls. The second ran the remaining 162.
After integrating [Review 60](../60/README.md) at `81915411`, the four
incoming fixtures and both new CAN fixtures passed in a separate run,
bringing the total to 238 distinct native fixtures. All twelve smoke
scenarios passed.
The Python target ran 122 tests including the Node.js case, and the
separate feature-state suite passed three more. The SUMO comparison
ran each backend on the basic case and all four coverage conditions.

The three CAN source changes also affected the recorded inputs for
twelve CAN and ISO-TP fixtures supporting verified assessments. All twelve
passed again on the combined tree. The [release results](executions.csv)
record these reruns and the two new CAN fixtures against the updated
[dependencies](dependencies.csv). Earlier debug results apply to the
earlier source snapshots.

## What the tests distinguish

| Check | Observation | Limit |
| --- | --- | --- |
| [PC5 sensing and feedback](../../../misc/cellular/test_pc5_replay.py) | Overlapping windows project five and two reservations in log order. Equal-power replies interfere on a shared resource. Separating them by slot or subchannel restores the isolated link budget. | The schedule is supplied. Both feedback ratios exceed the decode threshold. |
| [Braking decisions](../../../../examples/automotive/platform/test_risk_analysis.py) | Ten sensitivity summaries agree with direct redraws. Three altered live decisions fail. The thirty within-load assignments yield a mean of 5.3 contacts and eight totals at or below the observed count. | Direct redraws use the same per-episode decision function. Two reported statistics cannot identify every reassignment weight. |
| [Receiver clocks](../../../module/CanReceiverClockGroups_1.test) | Six receivers repeat three clock settings. The two matching MACs report both identifiers, the nominally mismatched pair reports neither and the data-rate mismatched pair reports only the Classical identifier. This holds with and without the sample listener. | The listener checks port labels in two time windows. It cannot establish individual bit values or whether a computation was reused. |
| [CAN queue](../../../module/CanLatestValueQueue_1.test) | A full queue admits replacements for seven keys sharing an identifier prefix. An eighth key fails admission. Only the seven new packet markers drain, in priority order. | The markers distinguish generations. They do not check payload or tag integrity. |
| [Emergency replay](../../../misc/automotive/test_emergency_replay.py) | After a backward seek, a seek to 1 s selects the last tied speed and queue updates and counts both reports accepted at that instant. Seeking after a case switch clears missing histories. | The Node.js harness substitutes browser controls and drawing. The check skips when Node.js is absent. |
| [SUMO backends](../../../misc/sumo/check-showcase-backends.py) | Both runs of the basic showcase record one follower MAC reception. Four coverage pairs match on 59,696 ordered time and power samples. | Recorded parameters and matching samples cannot exclude a physical error common to both backends. |

## Reproduce the checks

Use the [extended release build](../../../../README.md#extended-framework)
and source `setenv` at the repository root. The Python target includes the
braking, PC5 and emergency checks. Use normal Python for the platform
suite because its input checker requires assertions. Node.js 22 ran the
emergency case in this review.

```bash
export TMPDIR="$PWD/out"
make check-python
mapfile -t fixtures < <(tail -n +2 tests/reports/black-box/61/executions.csv | cut -d, -f2)
MODE=release tests/run-extended --wired-ned --jobs 3 --batch-generate "${fixtures[@]}"
python3 tests/misc/sumo/check-showcase-backends.py
```

The [input hashes](inputs.sha256) identify the six tests and the application,
simulation and configuration files changed in the working tree based on
`86c2da26`. Run `sha256sum -c tests/reports/black-box/61/inputs.sha256`
from the repository root to compare a checkout with these inputs.
