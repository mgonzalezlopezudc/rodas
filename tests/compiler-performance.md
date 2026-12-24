# Native fixture compilation

**Build the tester once per extended CI job.** This reduces recompilation when the tester changes and keeps warm suite time similar.

The [first extended run](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51606079937) after the guard and model changes at `cbcc564` took 8 min 29 s. In each mode 208 of 470 cacheable compilations hit. The native logs show 137 builds of `RodasProtocolTester.cc`, up from 34 in the [earlier study](runner-scaling.md). The tester implementation and 43 fixtures changed since `97af954`. Aggregate statistics alone cannot attribute individual misses.

## Measurement plan

Repeat the same commit with saved caches to check whether the misses persist. Compare two full batches per strategy in opposite order on one hosted runner per mode. Keep extended INET, fixture order, four workers, NED exclusions and isolated probes fixed. Include the tester build in elapsed time. Reject samples with failures, skipped fixtures or changed selections or verdict counts.

Check the cost of changing the tester separately on the first 12 CAN fixtures that reference it. After warming both paths, append a harmless compile-time assertion to the common source and rerun each path once. Check actual misses. Prefer the shared build if it eliminates the repeated misses and reduces this batch time substantially without slowing the warm suite by more than 5% in either mode. Two pairs screen for large effects. Runner variation limits precision. The separate target of 20% lower warm workflow time includes setup and reporting.

## Warm repeat

On the [unchanged commit](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51637374483), both modes hit all 470 cacheable calls. Debug native time dropped from 298.96 to 105.56 s and release from 390.02 to 56.42 s. The misses did not persist. Different hosts limit the time comparison.

## Shared tester decision

Use [tests/run-extended](run-extended) for extended CI. It accepts the same fixture arguments as [tests/run-test](run-test) and builds one temporary tester library for the batch. Each fixture still runs in a separate process with its own probe. Only fixtures that previously compiled the tester load it. Concurrent batches use separate directories. Ordinary local runs and stock CI retain the per-fixture build.

The [paired trials](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51637552517) reduced native compiler calls from 331 to 195 per full batch, including a drop from 137 tester calls to one. All eight full batches hit every cache entry, passed 197 fixtures without skips and matched the baseline counts of 272 verified runs per mode. The table shows wall seconds including library preparation.

| Mode | Workload | Separate tester builds | One shared build |
| --- | --- | ---: | ---: |
| Debug | Warm suite, two trials | 77.86, 79.10 | 77.19, 77.64 |
| Release | Warm suite, two trials | 35.40, 36.25 | 35.08, 35.69 |
| Debug | Changed tester, 12 fixtures | 10.06 | 4.59 |
| Release | Changed tester, 12 fixtures | 8.71 | 3.41 |

The warm differences were about 1%. These results do not support a 20% warm workflow speedup. The benefit is avoiding repeated compilation after changes. On the [12-fixture trial](https://github.com/mgonzalezlopezudc/rodas/blob/441d98e/tests/batches), misses fell from twelve to one in each mode. The separate builds ran first, so runner variation and filesystem warming may affect the size of the time savings. Do not extrapolate these percentages to the entire suite.

The local [deadline control](../audit/automotive-guard-followup/controls.py) invoked through the shared runner rejected both 100 and 2,999 µs stops for unfinished observation windows. It passed at 3,000 and 3,001 µs in debug and release.

## Reading the performance summary

The summary also separates native compiler misses from the combined total. For 10 or more native misses affecting at least 10% of cacheable calls, inspect `native-compiler.log` in the verification artifact. A direct lookup can miss and still hit after preprocessing. Count only final `cache_miss` entries. The summary flags a warm native slowdown when the previous run matches the workload and native inputs, both native hit rates reach 95%, and elapsed time rises by at least 20% and 5 seconds. These advisory thresholds help identify changes worth rerunning.

## Simulation CPU profiles

Google perftools 2.18.1 sampled local debug simulator stacks every 10 ms of CPU time with the `cbcc564` model, extended INET tree `a89dc9f`, the CI NED exclusions and each fixture's normal run selection, seeds and stop conditions. All four passed. The shares include callees and overlap. Counts are samples from this run only. They cannot measure speedups against a different host or build.

| Fixture | Samples | Frequent stack frames |
| --- | ---: | --- |
| Iso11898XlBerSweep | 1,898 | `CanBitTiming::buildFrameBitstream` 59.0%, `CanBus::emitOccupancySplit` 30.7% |
| Iso11898FaultInjection | 1,821 | `CanBitTiming::sampleFrame` 41.9%, `CanBitTiming::buildFrameBitstream` 29.7% |
| FlexRayLatestValueReception_1 | 799 | `OscillatorBasedClock::scheduleClockEventAt` 57.2%, `FlexRayController::handleDynamicBoundary` 52.1% |
| AutomotiveEventChainCanvasVisualizer_1 | 2,699 | `OscillatorBasedClock::scheduleClockEventAt` 68.6%, `FlexRayController::handleDynamicBoundary` 54.3% |

Investigate CAN bus occupancy accounting and FlexRay dynamic boundaries next. Any timing change needs independent checks for corrupted frames, resynchronization and simultaneous host deliveries.
