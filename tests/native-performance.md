# Native fixture performance

**Use four workers for extended CI and skip loading INET examples, showcases and tutorials during native tests.** On the tenth review, this cut median elapsed time by 35% in debug and 33% in release. It cost about 25–26% more CPU time and increased the estimated peak memory across workers. The five stock fixtures and local runs keep their existing settings.

## Results on the tenth review

Each row gives medians of three unprofiled runs on one GitHub Actions runner per mode. Limited loading excludes only the three INET packages. Every pass checked all 194 fixtures with zero skips, 264 verified runs and zero compiler cache misses. The results describe a warm cache. Parallel compilation can require more memory on a cold runner.

| Mode | Workers | NED loading | Wall s | CPU s | Summed RSS MiB |
| --- | ---: | --- | ---: | ---: | ---: |
| Debug | 2 | Full | 120.00 | 244.44 | 524 |
| Debug | 4 | Full | 88.22 | 346.54 | 978 |
| Debug | 4 | Limited | 78.09 | 305.69 | 941 |
| Release | 2 | Full | 83.29 | 170.77 | 458 |
| Release | 4 | Full | 61.99 | 240.65 | 815 |
| Release | 4 | Limited | 55.70 | 215.87 | 788 |

## Selecting a worker count

In the first study, eight workers were slightly slower than four and used nearly twice the summed resident memory. Each pass had 259 verified runs and zero compiler cache misses. Compare rows within a mode and study because the runner and fixture contents differed between studies. The [trial data](native-trials.csv) include warmups and profiles separately.

| Mode | Workers | Wall s | CPU s | Summed RSS MiB |
| --- | ---: | ---: | ---: | ---: |
| Debug | 2 | 162.64 | 331.36 | 524 |
| Debug | 4 | 118.37 | 464.15 | 974 |
| Debug | 8 | 120.80 | 478.55 | 1870 |
| Release | 2 | 53.93 | 109.08 | 433 |
| Release | 4 | 37.84 | 147.32 | 777 |
| Release | 8 | 38.58 | 152.90 | 1535 |

## Where the time went

The first study profiled each fixture at two workers. Median debug startup fell from 793 to 597 ms with limited NED loading. Median release startup fell from 259 to 213 ms. With full loading, the median probe build took 161 ms in debug and 108 ms in release. Median event execution took 17 ms and 2 ms respectively. The invalid DENM coordinates case produced its expected diagnostic before the finish marker, leaving 193 measurable fixtures for event execution.

The slowest fixtures spent most of their time executing events. The table shows the top two in each full-loading profile. Startup includes initialization through the first simulation loop. Event time sums completed loops as observed from Cmdenv output. These measurements include logging and can vary with output buffering.

| Mode | Fixture | Total s | Build s | Startup s | Events s |
| --- | --- | ---: | ---: | ---: | ---: |
| Debug | AutomotiveEventChainCanvasVisualizer_1 | 24.88 | 0.15 | 0.97 | 22.74 |
| Debug | Iso11898FaultInjection | 10.55 | 0.18 | 1.02 | 8.29 |
| Release | AutomotiveEventChainCanvasVisualizer_1 | 2.18 | 0.11 | 0.29 | 1.48 |
| Release | Iso11898FaultInjection | 2.14 | 0.12 | 0.31 | 1.14 |

## Measurement plan

[Worker study](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51569397632) uses the 194 fixtures from `0d22bc3` on a separate Ubuntu runner for each extended INET mode. The experiment branch keeps the workflow and driver used for the measurements. Each job warms the compiler cache, profiles two passes, then rotates 2, 4 and 8 workers through three rounds. Each round ends with a two-worker pass excluding the INET examples, showcases and tutorials from NED loading. This trial always follows the other three, so ordering can affect small differences.

Compare median wall time against two workers, checking CPU time, cache misses and memory cost. Require at least 10% improvement in both modes for a common worker change. Each trial checks the tracked paths, successful exits, zero skips and the same per-fixture verified run counts. CPU time includes the sampler. Summed process resident memory sampled every 250 ms counts shared pages repeatedly and can miss brief peaks.

## Keeping fixtures independent

On the study revision, 109 fixtures use `Define_ProtocolTestProgram()` to register a default program. Two fixtures also expose `::RecoveryObserver`. INET rejects a second default program in `ProtocolTestRegistry::setDefault`. Keep one process per fixture, reuse the compiled INET protocol test library and cached probe objects, and continue to run a fixture's selected configurations together.

## Reproduction

Build extended INET, its protocol test library and RODAS as described in the [test instructions](README.md). On a dedicated Linux machine with ccache, run `MODE=release python3 tests/benchmark-workers.py out/release-trials` from the repository root. Repeat with a debug build and a new directory. Each invocation runs 15 full passes and records the logs, profiles and trial measurements. Avoid concurrent compiler activity because the miss counter covers the whole compiler cache.

## Reusing build products on the tenth review

The [stock run](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51571416431) at `b01dc92` populated independent debug and release OMNeT++ caches. The [extended run](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51572034357) restored both simulator builds and missed both INET library caches as intended. It restored compiler caches from the previous extended source tree. The framework build step took 37 s in debug and 20 s in release. These measurements include incremental compilation of INET with cached objects. A runner without either cache still needs a full build.

Both extended jobs passed all 194 fixtures with zero skips and 264 verified runs apiece. Nine fixtures changed between the worker study and the tenth review, so a [second study](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51572948786) rotates the original two-worker setting, four workers, and four workers with the three NED packages excluded on the updated sources.
