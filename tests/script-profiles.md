# Where the analysis scripts spend time

## Repeated analysis with checked CSV exports

Running the analysis again on 50 saved platform cases took a median of 6.70 s
with matching CSV exports, down from 17.02 s. The first export can take longer
because the scripts also compute hashes and write receipts.

Before reusing a CSV, the platform and ITS-G5 replay scripts check its digest,
source files, vector indexes, vector timestamps, filter and exporter build.
They still parse the observations and run their checks. Each analysis reads
each highway log once, so the checker sees a changed log even when it reuses
an export.

| Saved input | Original median | With a matching export | Original CPU | With a matching export |
| --- | ---: | ---: | ---: | ---: |
| 50 platform cases | 17.02 s | 6.70 s | 7.01 s | 2.51 s |
| Four replay cases | 1.40 s | 1.16 s | 0.65 s | 0.47 s |

Each median covers three timed processes per version on the recordings below.
The order was original, revised, revised, original, original, revised. The
original scripts were from `654ffdb`. All eight output files matched byte for
byte after every invocation. CPU time combines user and system time, including
child processes. Other jobs shared the machine, so compare the paired results
within this table. These figures apply only to repeat analysis.

A trial combining the two highway exports produced the same per-run rows. It took 0.39–0.50 s versus 0.43–0.69 s for separate invocations, with one of three pairs slower when combined. Keeping one CSV per configuration lets a single damaged export be rebuilt independently. Corrupting the gateway CSV regenerated just its nine vectors. Changing a platform vector caused the campaign to reject the evidence before export.

## Original measurements

These wall times cover analysis of saved results, including Python startup and writing outputs. Each row summarizes three fresh processes on the same recordings. The profiler ran separately because it adds overhead.

| Script and input | Median | Range | Main cost in the profile |
| --- | ---: | ---: | --- |
| [Vehicle platform](../examples/automotive/platform/check.py), 50 cases | 11.33 s | 10.03–14.41 s | Exporting 1,020 scalars and 787 vectors. Validating input hashes took another 1.3 s. |
| [FlexRay scheduling](../showcases/flexray/analyze.py), two configurations | 2.90 s | 2.88–3.02 s | Importing the OMNeT++ results module accounted for 3.58 of 5.00 profiled seconds. Use the existing `all` option to share startup across studies when all recordings are available. |
| [ITS-G5 replay](../showcases/wireless/itsg5/replay/replay.py), four configurations | 0.90 s | 0.89–0.93 s | The four vector exports accounted for 0.85 of 1.59 profiled seconds. The highway parser also reads two event logs. |

The initial and final SHA-256 digests matched for the scheduling figure, replay HTML and report, and platform summary and observation tables. These measurements establish a baseline for these inputs. Other workloads shared the machine, so compare timings on the same host under similar load.

## Reproduce the measurements

The recordings used RODAS `a76c0b8`, OMNeT++ 6.5.0, SUMO 1.25.0 and Python 3.14.4 on Ubuntu 26.04 with an Intel Core i7-4790. Use a fresh directory for each study. Every configuration used run 0 and seed set 0.

* With stock INET 4.8.0 in release mode, record `EarlierSlotEmpty` and `EarlierSlotOccupied` in `showcases/flexray/scheduling` for 100 ms each. Save both sets of results under `$out/flex`.
* With the same release build, run `RODAS_MODE=release python3 examples/automotive/platform/check.py --jobs 3 --results "$out/platform"`. The campaign used 47 two-second runs and three five-second stops.
* With [extended INET](../README.md#extended-framework) in debug mode, run `python3 showcases/wireless/itsg5/replay/replay.py "$out/replay"`. The local stock debug library lacked the road network OSG visualizer, so the complete recording used the extended build. Both highway cases ran for 16 s with SUMO seed 42. The gateway cases ran for 240 ms.

From the repository root, set `out` to the absolute path containing those directories. Time each command three times with `/usr/bin/time -f '%e'`, then replace `python3` with `python3 -m cProfile -s cumulative` for a separate profile.

```bash
python3 examples/automotive/platform/check.py --reuse --results "$out/platform"
python3 showcases/flexray/analyze.py scheduling --results "$out/flex" --output "$out/fig"
python3 showcases/wireless/itsg5/replay/replay.py --reuse "$out/replay"
```
