# Where the analysis scripts spend time

Start with the vehicle platform’s result export when tuning repeated analysis. In a separate profiling run, the checker spent 10.82 of 13.28 seconds waiting for one `opp_scavetool` process. The checker already batches the 50 cases. Any attempt to reuse an export must still detect changed inputs, changed filters and missing evidence.

## Measurements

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
