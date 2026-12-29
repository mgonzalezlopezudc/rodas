# What does suppressing the second copy cost?

## Protocol

Compare ITS-G5, NR through the server, NR with MEC breakout, permanent duplication,
CAM-based duplication and experimental direct PC5. Use the same three SUMO cars
(seed 42), a brake at 1.21 s and ten versions of one warning at 100 ms intervals.
The first periodic CAM can arrive before braking. Repeat each case with normal
power, with all ITS-G5 transmitters at 1 pW and with only the lead transmitter
at 1 pW. These are imposed link failures. In particular the last case challenges
the assumption that hearing a peer predicts delivery to that peer.

Start with OMNeT++ seeds 0 through 3, using the same seed list for every cell.
Topology and event ordering can change random draws. Compare runs as units,
since ten versions in one run share channel and mobility history. Treat the
results as descriptive. The fixed geometry, free-space G5 model and disabled
NR fading and shadowing limit generalization. The primary outcome is the share
of offered versions accepted at the rear within an illustrative 50 ms deadline.
A missing version fails the deadline. The cost measure is the number of NR
warning submissions. The controls without a G5 warning should be insensitive
to G5 power except for changes in simulation event order.

Record each version by its DENM reference time. Report the longest consecutive
loss run and nearest-rank latency quantiles for accepted versions. Integrate
age of information from first acceptance through 3 s, recording time without
initial information separately. An empty latency or age indicates no acceptance.
Keep channel busy ratio, gNB allocated blocks per emitted scheduler sample and
PC5 occupied subchannel slots separate because their denominators differ.

Use the first SUMO sample on or after rear actuation as the displacement origin.
Measure travel through the first observed stop or final available sample and
mark censored observations. A vehicle that never receives an actuation has no
measured braking distance. Count SUMO collision records and retain front-bumper
spacing separately. Neither proves road safety.

## Replication

The first seed lost all ten adaptive updates in the one-way case. To check how
often the same outcome occurs with different CAM scheduling and direct slot
choices, extend the identical design to seeds 4 through 11. Keep all runs and
report each seed separately. This extension follows the initial observation
and leaves the number of vehicles and road geometries unchanged.

From the repository root with the release build selected, run the following
command to generate both batches together. Each invocation writes to a new
directory under `out/` and prints its path. The default uses the first four
seeds. The `runs.csv` file is written incrementally, so verify the planned
number of rows before interpreting it.

```sh
python3 integrations/simu5g/examples/braking/study.py --jobs 4 --seeds {0..11}
```

## Stopping-distance sensitivity

The one-second actuator hold ended before the rear car stopped. In a separate
seed-zero run on each nominal path, extend only the rear hold to 5 s and the
observation window to 6 s, leaving the initial speed, warning stream and lead
brake unchanged. Compare travel to the first zero-speed sample. The 100 ms
sampling grid limits the resolution of this distance. Keep these records
separate because their age integral and the vehicle response use a longer
horizon.

```sh
python3 integrations/simu5g/examples/braking/study.py --jobs 2 --seeds 0 --sustained-stop
```

## What the runs showed

The [216 runs](../../../../tests/reports/black-box/21/updates.csv) covered
2,160 distinct warning versions. In this experiment a recent CAM was a poor
reason to suppress redundancy when the two directions differed. The adaptive
sender saved every NR submission at nominal power, but made the same choice
when only the lead transmitter was weak. With symmetric suppression the
sender had no recent CAM and used NR for every version.

Each cell in the three delivery columns counts versions accepted within 50 ms
out of 120 offered. All versions that arrived met that deadline. The final
columns pool the 120 nominal latencies for a descriptive nearest-rank summary.

| Warning path | Nominal | Both G5 directions weak | Lead G5 weak | Nominal median | Nominal 95th percentile |
| --- | ---: | ---: | ---: | ---: | ---: |
| ITS-G5 | 120 | 0 | 0 | 0.248 ms | 18.139 ms |
| Nearby server | 120 | 120 | 120 | 14 ms | 14 ms |
| MEC | 120 | 120 | 120 | 14 ms | 14 ms |
| Hybrid | 120 | 120 | 120 | 0.248 ms | 14 ms |
| Adaptive | 120 | 120 | 0 | 0.248 ms | 18.139 ms |
| Experimental PC5 | 120 | 120 | 120 | 8 ms | 13 ms |

In every unsuccessful run all ten updates were missing, leaving the receiver
uninformed for the entire 1.79 s observation window after the brake. The mean
of the per-run nominal information ages was 247.5 ms for adaptive delivery and
247.2 ms for hybrid delivery. These values include 890 ms after the final
generation time during which the last received version continues to age.

At nominal power, hybrid service used 120 cellular submissions and adaptive
service used none. Both had a mean lead-station ITS-G5 busy fraction of
0.00291. The hybrid runs averaged 0.00333 allocated blocks per emitted
scheduler sample in each direction at the serving base station. PC5 used ten
subchannel slots per run. These figures describe a particularly light load.
Even the NR-only and PC5 cases retained background ITS-G5 beacons.

The three-second runs ended without a complete rear stop. The car traveled
19.15 m from the first post-actuation sample through the last sample whenever
the actuator operated. In the [six sustained-hold runs](../../../../tests/reports/black-box/21/stops.csv)
the rear position was 39.45 m at 1.3 s and 62.26 m at its first zero-speed
sample at 4.6 s. The measured displacement of 22.81 m excludes motion before
the first sample. All six sampled rear trajectories were identical. The
100 ms SUMO grid grouped the different actuator times into the same step.
No run recorded a collision, including those with no accepted warning.

## Why did the nominal hybrid tail improve?

Only seeds 3 and 9 produced nominal ITS-G5 delays above 1 ms. Every second
version waited about 18 ms in seed 3 and 23.5 ms in seed 9. The lead station's
`edcaf[3].inProgressFrames` queue vector shows the corresponding residence
times. In the hybrid runs, the 14 ms cellular copy reached the rear first
for those versions.

For a diagnostic control, disable only the lead interface's decentralized
congestion control (DCC) admission gate. All ten versions in each of the two
reruns then took 0.248 ms. This isolates an admission effect in this setup.
The low average busy fraction alone did not predict these delays. The
following command repeats the four runs from the braking example directory
with the integration environment active.

```sh
python3 - <<'PY'
from pathlib import Path
import tempfile
from compare import ROOT, simulate

folder = Path(tempfile.mkdtemp(dir=ROOT / "out"))
for seed in (3, 9):
    for gate in ("true", "false"):
        options = ("--*.updateStream=true", "--*.front.brake.brakeTime=1210ms",
                   f"--*.front.wlan.dccEnabled={gate}")
        data = simulate("ItsG5Only", seed, folder / f"{seed}-{gate}", options,
                        ("offered", "accepted", "queueingTime", "camTransmitted"))
        print(seed, gate, [round(1000 * (t - v), 6) for t, v in data["stream", "accepted"]])
PY
```
