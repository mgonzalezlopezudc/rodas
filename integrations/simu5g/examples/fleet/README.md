# A matched fleet experiment

## Protocol

Offer the same time-stamped payloads to the RODAS ITS-G5 interface, a Simu5G
standalone NR server, an NR edge host and the experimental PC5 pool. Compute
a fifth result for a receiver taking the earlier G5 or server delivery. This
last comparison assumes independent radios and no shared processing cost.
The paired replay isolates delivery timing. It does not feed decisions back
into the traffic simulator.

Use highway, urban junction, rural road and tunnel profiles with 10, 50, 100,
250 and 500 vehicles. Generate a SUMO trajectory and a fixed offer list once
per environment, population and seed. Use at least three independent seed
values for uncertainty estimates. After 500 ms of radio startup, each source
offers a message every 100 ms at a randomized but fixed phase. Rotate payloads
representing CAM (200 bytes), DENM (300 bytes), CPM (500 bytes) and platoon
control (100 bytes). These are load profiles with a sequence and destination
header, without facilities encoding. For each sender, observe a fixed nearby
car on the same approach. Every trial includes a 300 ms drain interval.

The primary measure is the fraction of all offers delivered to their observer
within 50 ms, including losses in the denominator. Compute per-run delivery,
latency quantiles conditional on arrival, consecutive losses by source, time
to first information, and time-weighted freshness after initial reception.
Count only newer versions in freshness calculations. Compare policies on
paired run differences. Use two-sided 95% Student intervals across seed means
and flag the limited precision of small samples. Keep retransmissions and
cross-path duplicates out of the denominator. Report incomplete simulations
and never count a missing run as a loss.

## Run the experiment

Use the [extended release build](../../README.md#build-the-optional-modules) and
install SciPy in the Python environment used for analysis. From this folder,
run the following commands. Each campaign prints its output directory on
the first line. Keep the two directories separate and supply both to the
analyzer. A single invocation of `campaign.py` without `--sizes` also runs
the full design.

```sh
python3 campaign.py --sizes 10 50 100 --paths PC5 G5 Uu MEC --jobs 3 | tee small.log
python3 campaign.py --sizes 250 500 --paths PC5 G5 Uu MEC --jobs 4 | tee large.log
small=$(head -1 small.log)
large=$(head -1 large.log)
python3 analysis.py "$small" "$large" --output results
python3 usage.py "$small/highway-100-1"
```

A quick pilot can use `--sizes 10 --roads highway --seeds 1`. The analyzer
leaves intervals blank with fewer than three seeds. For each run, inspect
`command.json`, `run.log` and `events.csv` in the path directory. The runner
requires the requested end time before recording each run ID and output
hash in `trial.json`. The analyzer checks these hashes, verifies that every
path accounts for the complete offer set and rejects repeated trials.
The [recorded report](../../../../showcases/wireless/cellular/comparison/)
uses the default four offers per source, all three seeds and all road and
population levels. Regenerate its files by copying the contents of
`results` and the supplementary `usage.csv` into that directory. The two
[replay exporters](../../../../showcases/wireless/cellular/) use separate inputs.

### Repeat only the work that changed

For a new analysis of the same experiment, rerun `analysis.py` on the saved
campaign directories. When the model changes, start with a pilot on the
affected radios. A paired comparison still requires all four paths in each
trial.

#### Select radios from local edits

From the repository root, preview the pilot with [run-changed](run-changed).
After editing compiled code, rebuild the extended release libraries before
launching. The selector uses the current build and has no effect on CI.

```bash
fleet=integrations/simu5g/examples/fleet
"$fleet/run-changed" --list
make simu5g MODE=release -j4 && "$fleet/run-changed"
```

For example, editing only `FleetRadio.cc` selects `highway-10-1 PC5`.
The [direct network](Fleet.ned) instantiates that radio, while the other
three configurations use `FleetTrace`. The selector combines the paths
for staged, unstaged and non-ignored untracked changes relative to `HEAD`.
Use `--base origin/main` to include work committed on a branch.

| Changed input | Pilot paths |
|---|---|
| `FleetRadio.cc`, `.h` or `.ned` | PC5 |
| `FleetTraffic.cc` or `.ned` | G5, Uu, MEC |
| RODAS IEEE 802.11 link or physical layer | G5 |
| `cellular.ini`, `cells.ini` or either address map | Uu, MEC |
| Markdown, `doc/`, `tests/` or the selector itself | None |
| Shared inputs such as `traffic.py`, or any unrecognized file | All four |

The default pilot uses ten cars on the highway with seed 1. Above 253 cars,
the cellular configurations switch from `radio/ipv4.xml` to `fleet.xml`.
Editing `fleet.xml` selects 500 cars, and editing both maps selects both
sizes. An explicit size selection must exercise each changed map.

In a checkout with unrelated edits, `--files` limits the comparison to
the named repository-relative files or directories. For example, the
following command runs three seeds if the named radio source changed.
Use `--list` first to see the cases without launching any simulations.

```bash
"$fleet/run-changed" --files integrations/simu5g/src/rodas/cellular/FleetRadio.cc \
    --sizes 500 --roads highway --seeds 1 2 3
```

An empty selection launches nothing. To request a path independently
of Git, run `python3 "$fleet/campaign.py" --paths PC5 --roads highway --sizes 500 --seeds 1`.
Pilots produce fresh campaign directories. Inspect the selected paths'
event logs there. Keep results from different builds separate, and run
the full experiment when changing dependencies between radios.

#### Isolate and resume a campaign

If another build may replace RODAS during a long run, add `--isolate` to
either `run-changed` or `campaign.py`. From the fleet directory, the
following Bash example starts a short pilot and records
its directory on the first line of `pilot.log`. The process exits as soon
as the work finishes. During a long case, `--progress 60` reports the number
of outstanding cases on stderr after a minute without a case completion.

```bash
set -o pipefail
python3 campaign.py --isolate --sizes 10 --roads highway --seeds 1 --progress 60 | tee pilot.log
```

Once `manifest.json` exists, a stopped campaign can continue from its last
completed path. Use the same checkout and environment. The worker count
and progress interval may change on resume.

```bash
pilot=$(head -n 1 pilot.log)
python3 campaign.py --resume "$pilot" --jobs 2 --progress 60
```

The private `.runtime` directory holds copies of the RODAS launcher,
libraries, network descriptions and fleet configuration. A resume runs
those copies even after a local rebuild. Start a new campaign to measure
changed code. Keep OMNeT++, INET, Simu5G, SUMO and the campaign scripts
stable throughout the experiment. These dependencies remain external.
The runner checks their fingerprints and the recorded design before
resuming. Only resume a directory you trust, as it contains executable code.

After each completed radio path, the runner saves the run ID and hashes of
the command, log and event file. Missing or changed evidence causes that
path to run again. A change to the shared traffic or motion inputs causes
the whole trial to run again. Superseded files remain under
`.previous-*` directories. The analyzer accepts complete campaigns with
matching runtime fingerprints and keeps older campaigns separate.

## What changes between runs?

[traffic.py](traffic.py) builds the SUMO roads and samples positions every
100 ms. The two directions of travel share a straight road except on the
urban layout, where four approaches lead to a signalized junction. A car
starts 85 m or more from the junction and cannot reach it during the short
trace. The experiment concerns approaching traffic. The separate
[driving experiments](../braking/driving.md) actually traverse a junction.
The tunnel is a straight, two-lane-per-direction profile. Only PC5 applies
an extra tunnel loss, an assumed 8 dB. The [fleet radio guide](../../sidelink/fleet.md)
explains the link-budget assumptions. None of the four traffic layouts
represents a measured site.

Every sender chooses a fixed nearby observer, preferring the next car back
on its lane. Some end vehicles share an observer. The PC5 model uses the
latest position sample, while INET replays BonnMotion trajectories. The
technologies use a common list of application offers and have different
lower-layer costs and propagation models.

* ITS-G5 uses the RODAS interface with 20 mW transmit power, a scalar
  free-space medium and a private EtherType (0x88b6). DENM uses user priority
  7 and other traffic uses 3. Only the designated car counts a broadcast.
* Two Simu5G cells share a 2 GHz carrier with 50 resource blocks, dynamic
  association, uplink and downlink interference, and no fading or shadowing.
  The server path adds 5 ms on each direction of its access link. The MEC
  path uses a preinstalled edge application. Both use a 1 ms relay delay.
  For 500 terminals the [address plan](fleet.xml) widens the UE prefix to
  /22 because a /24 cannot hold the population.
* PC5 uses the default 5.9 GHz, 23 dBm, 30 kHz spacing, MCS 13, five
  subchannels and blind repeats. The experiment runs only four periods,
  so it includes initial selection and short-term sensing. Studying
  steady-state reselection calls for a longer run with `--periods`.
* Hybrid uses the first arrival across the ITS-G5 and server logs. An
  unconditional copy consumes resources on both paths. The receipt-based
  [adaptive policy](../../guide.md) runs separately with encoded warnings.

## Read the results

[trials.csv](../../../../showcases/wireless/cellular/comparison/trials.csv)
contains one row per seed, path and traffic class, plus mixed traffic
(`All`) and two paired differences. In [summary.csv](../../../../showcases/wireless/cellular/comparison/summary.csv),
each `_ci` column gives the half-width around the arithmetic mean. With
three trials this is 4.303 times the sample standard deviation divided by
√3. The intervals use variation between seeds, can exceed physical bounds
and provide little information about rare events. They are descriptive
and have no multiple-comparison adjustment.

Delivery ratio (`pdr`) and timely delivery (`timely`) are percentages.
The nearest-rank 95th percentile and mean delay use successful deliveries
only. A positive hybrid difference in delay can therefore arise simply
because the second radio rescued otherwise missing messages. For each
source, the first-information clock starts at its first offer. After the
first delivery, integrate time since generation of the freshest received
version until the simulation ends, ignoring reordered older arrivals.
Average these time-weighted ages across informed sources. Check
`informed_pct` for excluded sources. With a single offer per class, that
class's age largely reflects the remaining observation time. In mixed
traffic every class refreshes the source timestamp. `worst_burst` counts
the longest consecutive loss sequence for any one source.

For delivered DENM profiles, `projected_m` estimates stopping distance as
*v d + v² / (2 a)*. Here *v* is the destination speed at the preceding SUMO
sample, *d* the network delay in seconds and *a* an assumed constant
4.5 m/s². At 15 m/s a 40 ms delay adds 0.6 m to 25 m of braking. Losses
have no finite estimate under this rule. The [closed-loop stops](../../../../tests/reports/black-box/21/stops.csv)
instead record the response to sustained control. Fleet traffic remains
open-loop and the collision counts apply to the common SUMO input.

### Resource use

For PC5, `occupied_pct` counts the union of occupied slot–subchannel pairs
over the 400 ms offer window plus a 20 ms delay budget. Overlapping signals
count once. For example, highway seed 1 with 100 cars occupied 32.19% of
the grid. To examine other radios, [usage.py](usage.py) repeats that trial
with measurements enabled and requires byte-identical application event
logs. The [supplementary measurements](../../../../showcases/wireless/cellular/comparison/usage.csv)
use the four 100 ms offer windows, with one average per observer or cell.

| Measurement | Highway, 100 cars, seed 1 |
| --- | ---: |
| ITS-G5 received busy time above −85 dBm, mean over cars | 26.46% |
| Server uplink / downlink allocated blocks, mean over cells | 4.41% / 3.08% |
| MEC uplink / downlink allocated blocks, mean over cells | 4.57% / 3.24% |

Each cell contributes 400 scheduler samples per direction divided by
50 available blocks per sample. Local busy time, network-wide occupancy
and scheduled allocation have different denominators. A smaller percentage
alone cannot establish more efficient use of spectrum.

## What the 500-car highway runs show

In the three highway seeds the server and edge host delivered every
offer. Their difference appears when a warning has a deadline. Moving
the relay to the edge increased the fraction received within 50 ms by
2.30 ± 1.99 percentage points in the paired comparison. Each row below
summarizes three trials of 2,000 offers each.

| Path | Delivered (%) | Within 50 ms (%) | Mean of per-run 95th percentiles (ms) |
| --- | ---: | ---: | ---: |
| ITS-G5 | 83.25 | 83.25 ± 1.80 | 2.82 |
| NR server | 100 | 95.52 ± 1.90 | 49.33 |
| MEC | 100 | 97.82 ± 1.62 | 34.00 |
| PC5 | 98.02 | 98.02 ± 0.31 | 15.50 |
| Hybrid | 100 | 98.90 ± 0.50 | 32.00 |

The 2.82 ms figure for ITS-G5 describes only the copies that got through.
Adding the server path rescued 16.75% of all offers and delivered
15.65 ± 2.07 additional percentage points by the deadline. The longer
delay tail of the combined path includes those rescued messages. At the
urban approaches the corresponding timely gain was 6.10 ± 1.51 points.
Changing the geometry also changes the receiver distances and competing
traffic, so the two gains cannot be ascribed to building obstruction alone.

A separate repeat of the first highway seed produced identical application
and PC5 event files for all four paths. It contributes no extra sample
to the intervals. To repeat that check, run the campaign again with
`--roads highway --sizes 500 --seeds 1` and compare the four
`events.csv` files with the originals.

### Reproduction check

The library hashes in [inputs.json](../../../../showcases/wireless/cellular/comparison/inputs.json)
describe campaign startup. A concurrent build replaced the main RODAS
library during the 250-car batch. An isolated build therefore repeated all
48 simulations for that size. The traffic lists, mobility inputs and
every application and PC5 event file matched byte for byte. The
[repeat records](../../../../showcases/wireless/cellular/comparison/repeats.csv)
pair the run identifiers and give each shared event digest and the repeat
library hashes. They include the four 500-car repeat runs described above.
The runner now checks library identity before and after each simulation
and rejects a campaign if it detects a rebuild.
