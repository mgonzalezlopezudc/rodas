# Degraded perception and bounded braking

**All 148 extended release runs passed the registered checks.** The 16 core
rows matched debug exactly. The [study](../../../../examples/automotive/resilience/README.md)
explains why some runs still ended in pedestrian contact. The
[comparison](comparison.csv), [paired estimates](paired.csv) and
[interactive replay](../../../../showcases/automotive/resilience/index.html)
retain the adverse outcomes.

## Evidence and scope

On 29 December 2026 a fresh reviewer examined the
[checker](../../../../examples/automotive/resilience/check.py) and
[campaign launcher](../../../../examples/automotive/resilience/campaign.py)
on the working tree based on `c8c6bdf0`. The reviewer could read the
[Phase 6 test helpers](../../../../examples/automotive/intersection/check.py),
[ACF capture reader](../../../../examples/automotive/acf/check.py),
configuration inputs, scene and policy notes. The reviewer derived the
failure conditions before reading the four claims, without implementation
sources or run results. The [register](../../../quality/reviews.csv)
identifies the final reviewed snapshot.

| Question | Required observation | Limit |
| --- | --- | --- |
| Can an intervention survive loss of evidence? | In Gap and Prediction the first risk occurs at 3.04 s. Legacy withdraws at 3.12 s. Retained policies enter degraded state then, brake 200 ms after first acceptance and leave over 3 m clearance. | Prediction checks one Kalman position variance at 4.04 s. Other covariance values and rejection of inconsistent measurements can still be wrong. |
| Does the commanded ramp respect physical limits? | Four cases constrain the brake onset, estimated distance, saturation levels, an early speed and a later 20 ms speed change. | Intermediate trajectory and measured stopping distance can differ. |
| What does overload change? | The accepted station sequences distinguish FIFO, newest waiting first and a 500 ms verifier. The adaptive burst selects both refresh intervals. | Counts and sequences cannot map every verification job to its payload or prove that the feedback threshold alone caused each change. |
| Are the inputs paired? | Sender sensor and encoded logs agree within each noisy route and seed, and across Periodic and Mode2. Two walkers reach the lane centre at 5 s in Complex. | Equal sender logs do not establish equal reception, identical local sensing or a benefit of any policy. |

On separate copies of the output the checker rejected six changes. They
reset the degraded state at 3.12 s, zeroed the Kalman sigma at 4.04 s,
zeroed the stopping estimate in Dry, inserted a zero adaptive interval,
changed an accepted station in Fresh and removed the matching run identifier
in NearMiss. All 106 Python tests passed. Fresh extended release runs of
the earlier [47-case](../16/README.md) and [55-case](../17/README.md)
studies reproduced their published CSV and replay files byte for byte.

## Measurement window

The local builds used OMNeT++ 6.5.0, extended INET tree
`a89dc9f21ee31a6dc6c08a23764506a74545fb8c`, SUMO 1.25.0, libsodium and
PyCryptodomeX 3.24.2. The RODAS libraries were `libRODAS_ext.so` and
`libRODAS_ext_dbg.so`. The study uses no warm-up, a 16 s limit, SUMO seed
42 and OMNeT++ seed sets 0–11 for the paired trials. Four policies on
two routes account for 96 of the runs. The other 52 include deterministic
controls and sensitivity cases. The checker verifies scalar and vector
identities against the log and reads signal timestamps at picosecond
precision. The 20 ms grid has 800 samples. The fast car leaves the
scene early, so its replay and clearance measurements end at the last
live car sample. Signal and command logs cover the full run.

* Clearance is the signed gap between a 4.5 m by 1.8 m car and a 0.30 m
  radius pedestrian, minimized over walkers and samples. Zero or less
  counts as contact. The floor is −0.30 m. Impact speed is the car's speed
  at the first such sample. This calculation excludes collisions with
  other vehicles and cyclists and can miss between-sample contact.
* Braking time sums actuator intervals, counting any open interval up to
  the time limit. Jerk is the largest absolute second difference of
  logged speed divided by 0.02². It includes SUMO acceleration changes,
  stops, releases and rounding. It can exceed the prescribed ramp jerk.
* Report age uses accepted remote objects. Maximum delivery delay runs
  from command issue to sink acceptance. Recovery measures the first
  transition from all retained tracks degraded to at least one observed
  hazard, even if a clear period intervenes. Blank fields mean the
  defining event or measurement was absent.
* The peak busy fraction is local to the car. Drops count verifier
  overflow, losses count injected receiver discards and the report total
  counts accepted remote objects. CAN frame contents are checked at
  both buses. The Ethernet inspector displays captured frames without
  asserting end-to-end equivalence of the Ethernet payloads.

## Second encounter

The principal table keeps the original `Repeat-kalman-0` contact. As a
separate sensitivity check, keep the same sender traces and increase only
the projected travel allowance. From the repository root with both extended
builds available, run

```bash
root=$(mktemp -d "$PWD/out/repeat-margin-XXXXXX")
cd examples/automotive/resilience
for mode in release debug; do
    dest="$root/$mode/Repeat-kalman-0"
    mkdir -p "$dest"
    rodas --"$mode" -u Cmdenv -c Repeat -r 0 \
        '--*.car.perception.policyMode="kalman"' \
        '--*.car.perception.uncertainty=0.8m' \
        --result-dir="$dest" >"$dest/run.log" 2>&1 || exit 1
    python3 -c 'from check import inspect, Path
import sys
print(inspect(Path(sys.argv[1]), ("Repeat", "kalman", 0))[0])' "$root/$mode"
done
```

Both modes produced 41 commands, two interventions, 7.099983 s of braking
and 4.785009 m minimum clearance. After release at 7.10039487 s, the
second warning occurred at 7.38 s, followed by braking at 7.58038987 s.
The roadside sensor and encoded logs matched the original run. The two
extra runs are excluded from the paired statistics.

To check the same allowance beyond the two-walker scene, we repeated the
filtered policy on both noisy routes with seeds 0 through 11. In these
[24 additional release runs](allowance-0.8m.csv), the number of sampled
contacts fell from 11 to 10 on the conflict route. Seed 0 was the additional
case that avoided contact. No near-miss run applied the brake. The logged
remote sensor and encoded inputs matched their corresponding principal
runs. These are exploratory comparisons on the same seeds.

To reproduce the extra rows from the resilience example directory, run
the following with the extended release build active. The output directory
is separate because the case names identify the same routes and seeds.

```bash
python3 - <<'PYTHON'
from check import campaign, inspect, subprocess, table, tempfile, Path
root = Path(tempfile.mkdtemp(prefix="allowance-", dir=campaign.ROOT / "out"))
rows = []
for case in campaign.TRIALS:
    for seed in range(12):
        run = (case, "kalman", seed)
        dest = root / campaign.name(run)
        dest.mkdir()
        with (dest / "run.log").open("w") as log:
            subprocess.run(["rodas", "--release", "-u", "Cmdenv", "-c", case, "-r", str(seed),
                            '--*.car.perception.policyMode="kalman"',
                            "--*.car.perception.uncertainty=0.8m", f"--result-dir={dest}"],
                           stdout=log, stderr=subprocess.STDOUT, check=True)
        rows.append(inspect(root, run)[0])
table(root / "allowance-0.8m.csv", rows)
print(root)
PYTHON
```

## Reproduction checks

From the repository root, verify [input hashes](inputs.sha256) with
`sha256sum -c tests/reports/black-box/18/inputs.sha256`. Follow the
[run instructions](../../../../examples/automotive/resilience/README.md#reproduce-or-resume)
for release and repeat the short suite with `--mode debug` after building
debug. The manifest is local to each campaign. Browser checks in Chromium
covered the 148 recorded runs, policy selection, synchronized seeking,
packet inspection, coverage overlays, summary filtering and mobile layout.

A local resume trial regenerated one missing debug run and reproduced the
core CSV. Switching the same directory to release was rejected. An older
copy was compacted and its archived CSV matched the original. The short
CI measurement command was exercised locally with an artificially low
reference to trigger its warning. Hosted scheduling and cache reuse remain
unverified.
