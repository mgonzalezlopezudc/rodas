# Multi-object perception review

**All 46 crossing runs passed in extended debug and release.** The two
[run summaries](comparison.csv) were identical. The car accepted the
crossing walker at exactly 500 ms of measurement age. Delaying that
segment by one more microsecond left only the pavement walker and the
parked car, and neither triggered a warning. The
[experiment guide](../../../../examples/automotive/perception/multi.md)
explains the workload, the observed speed response and the clearance limits.

## Independent source review

Two independent reviewers examined the working snapshot based on
`50ad2dd6` on 29 December 2026. Each received one test with its permitted
inputs and the applicable experiment policy. They derived failure conditions
before checking the [seven regression claims](../../../quality/claims.csv).
The [register](../../../quality/reviews.csv) records the final review
contexts and combined fingerprints. The [input hashes](inputs.sha256)
identify the test sources, helpers, scenario definitions and model changes
for this report.

| Reviewed test | Distinguishing observation | Scope |
| --- | --- | --- |
| [CrossingTracks_1.test](../../../unit/CrossingTracks_1.test) | At the 500 ms refresh both eligible tracks are selected. An ambiguous third observation prevents a merge. | The retention clock is controlled directly. The one-tick expiry probe checks the count. |
| [check_multi.py](../../../../examples/automotive/perception/check_multi.py) | Both wire orders warn at 4.102 s. Identical encoded segments give different accepted sets around the age limit. Position residuals scale with the paired error setting. | Selected wire fields rely on logged truth and ID mappings. Aggregate channel activity cannot identify individual lost radio packets. |

The unit review identified a dependency on output order. The final test
checks membership and finds the projected estimate by station and object.
The scenario review identified a missing check on position perturbations.
The final checker compares logged coordinate errors at 0.25 and 1 m
standard deviation within 2.51 cm after scaling. This does not verify
a probability distribution or the subsequent encoding of noisy positions.

## Local execution and reproduction

Use OMNeT++ 6.5.0, extended INET staged tree
`a89dc9f21ee31a6dc6c08a23764506a74545fb8c`, SUMO 1.25.0 and Pycrate
0.8.1. The schema inputs are ETSI TS 103 324 V2.1.1 Annex A and CDD
V2.1.1. See the [schema hashes](../../../../_scripts/extension-asn.sha256)
and [syntax adaptations](../../../../examples/automotive/wire_vectors.py).
The simulation used fixed station identities and unsigned packets.

From the project root with the extended environment active, run

```bash
sha256sum -c tests/reports/black-box/15/inputs.sha256
for mode in release debug; do
    make -j4 MODE="$mode"
    MODE="$mode" tests/run-test tests/unit/CpmCodec_1.test tests/unit/CrossingTracks_1.test
    python3 examples/automotive/perception/check_multi.py ../inet-standards --mode "$mode" --jobs 4
    python3 examples/automotive/perception/check_cpm.py ../inet-standards --mode "$mode"
done
python3 examples/automotive/perception/check.py
```

The two native fixtures passed in each mode. The final scenario checker
was evaluated on saved output from fresh debug and release runs. The
older five CPM cases reproduced 120 reports per mode. The release
controls also retained the Salzburg 250 and 251 ms decisions, the
private crossing cases and the roadwork checks.

Three separate edits to copies of release logs failed on replay. Moving
the walker's acceptance from 4.600000 to 4.600001 s in `AtLimit` failed
the age check. Removing an encoded record from `Segment` failed the
packet count. Changing the first walker's logged east coordinate from
50 to 51 m in `Ordered` failed the independently decoded position check.
These controls challenge selected observations. They provide no
certification of the complete protocol or of collision prevention.
