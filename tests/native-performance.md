# Native fixture performance

In the first worker study, median release startup took 259 ms with full NED
loading. Median event execution took 2 ms. For short fixtures, check which
network definitions the simulator loads before looking for a slow event
handler.

For extended CI, use four workers, extract fixtures in a batch, load fewer NED
files and share probe build rules. The [startup
study](#where-startup-time-goes-at-bf48325) covers the current settings. Stock
checks and ordinary local builds retain their original framework flags. See
the [performance guide](README.md#reading-the-performance-summary) for the
other studies.

To reproduce the extended native step, build RODAS and the extended dependencies, then run the following in Bash from the repository root. Choose a new durations file for each measurement.

```bash
mapfile -d '' -t fixtures < <(git ls-files -z 'tests/*.test')
MODE=debug OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials' \
    tests/run-extended --wired-ned --reuse-probe-rules --reuse-launcher --jobs 4 --batch-generate \
    --keep-going --durations durations.jsonl "${fixtures[@]}"
```

## Reusing the simulator command

`--reuse-launcher` asks the INET launcher to resolve the simulator executable and its arguments once per batch. INET normally prefixes that command with `TOOL` for a debugger. The runner uses that hook to write a NUL-separated argument list in its private directory. Each fixture starts a fresh simulator with its own probe, configuration and NED exclusions. A user-supplied `TOOL` or a fixture with `%env:` keeps the normal launch path. Use Bash 4.4 or newer for the cached argument list.

The [first comparison](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51846643927) saved the whole launch command, including RODAS options, and used the order original, saved, saved, original. The [second comparison](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51847294958) used the reverse order and saved only INET arguments. Keeping the RODAS launcher lets it set image and library paths for each fixture. The second version also checks for environment overrides.

| Trial | Mode | Original mean s | Reused mean s | Wall time saved |
| --- | --- | ---: | ---: | ---: |
| Whole command | Debug | 47.56 | 45.25 | 4.9% |
| Whole command | Release | 25.24 | 22.95 | 9.1% |
| INET arguments | Debug | 31.23 | 30.17 | 3.4% |
| INET arguments | Release | 37.78 | 36.70 | 2.9% |

Each row compares two passes per variant on the same runner with four workers. All passes matched fixture names and per-fixture run checks, with 197 passes, 272 explicit run checks and zero skips. The rows used different runners, so compare within a row. These measurements cover the native step alone.

## Reusing build rules and limiting startup

At `e8f62da`, 82 fixtures still used the broader extended NED path. In a local four-worker profile of those fixtures, median startup took 1.96 seconds in debug and 1.01 in release. Median event execution took 0.077 and 0.018 seconds for the 81 fixtures with completed loop markers. The invalid DENM coordinates check ends before the finish marker. Other builds ran concurrently, so use these figures to locate costs. Use the paired hosted comparison below to estimate the change.

The reduced NED path now covers 11 unit fixtures and 16 module fixtures for FlexRay, CAN, wire junctions, J1939 and UDS in addition to the 115 wired protocol fixtures. The remaining 55 keep the broader path. Excluding the entire INET and RODAS package roots failed during network validation, even for a unit fixture. The runner keeps the same interfaces as the wired protocol tests.

OMNeT++ loads and validates the selected network definitions in each simulator process. Embedded NED text still goes through loading and validation. Reusing an initialized simulator across fixtures would also share registrations for probes that define the same class name. Keep a fresh process for each fixture.

Instead, `--reuse-probe-rules` lets probes with a single generated C++ source share the rules produced by `opp_makemake` within one batch. The first worker for each set of probe flags publishes a complete Makefile. Other workers copy it and override the object path. Each probe retains its own source, object, shared library and diagnostics. More complex layouts use ordinary Makefile generation. A local comparison of six probes spanning both FlexRay header options, CAN and a unit case produced identical compiler and linker commands.

### Isolating the two changes

A local debug comparison used 11 unit fixtures and the six CAN, wire junction, J1939 and UDS module fixtures. With four workers and warm probes, the four settings ran in table order and then in reverse. Each cell averages the two within-pass medians across the 17 fixtures, in milliseconds.

| Setting | Probe build | Simulator startup | Fixture elapsed |
| --- | ---: | ---: | ---: |
| Previous | 194 | 830 | 1,266 |
| Reduced NED only | 212 | 475 | 915 |
| Shared rules only | 135 | 865 | 1,263 |
| Both | 132 | 506 | 907 |

Sharing the rules lowered the build cost in both comparisons. Its effect on total time for these short fixtures was small compared with the startup reduction. The profiles include wrapper overhead. Use unprofiled batches for wall time.

### Paired results

The [hosted experiment](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51697390807) ran the previous settings, two passes with both changes and the previous settings again on one runner per mode. It used environment switches and a Make wildcard for the probe objects. The final runner explicitly supplies the single object path and falls back for multiple sources. Wall time includes shared support preparation. The last column compares means.

| Mode | Previous wall seconds | Updated wall seconds | Reduction |
| --- | ---: | ---: | ---: |
| Debug | 114.23, 112.06 | 106.12, 106.28 | 6.1% |
| Release | 49.53, 48.97 | 43.85, 44.21 | 10.6% |

All eight passes ran 197 fixtures without skips. The 272 verified runs matched by fixture, and all 196 native compiler calls hit the cache. The runner generated 9 Makefiles per optimized pass, down from 195. The number can vary because workers may generate the first rules concurrently. Summed worker time for builds fell from 48.58 to 32.85 seconds in debug and from 42.65 to 27.87 in release. The hosted runs missed the 55 and 30 second wall time targets. Runner speeds vary substantially, so compare settings within each pair.

### Reproduction

Build extended INET, its protocol test library and RODAS. From the repository root, use Bash with a fresh durations file for each pass. Repeat in release mode. Omit `--reuse-probe-rules` to regenerate every Makefile. Omit `--wired-ned` to investigate a dependency missing from the reduced path.

```bash
mapfile -d '' -t fixtures < <(git ls-files -z 'tests/*.test')
MODE=debug OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials' \
    tests/run-extended --wired-ned --reuse-probe-rules --jobs 4 --keep-going \
    --durations durations.jsonl "${fixtures[@]}"
```

## Wired protocol startup at `e8f62da`

Each fixture starts a new simulator so probes can register the same class names safely. Before the first simulation event, OMNeT++ loads and validates the network definitions (NED files) on its search path. For example, INET's test library includes a tap radio medium that depends on the wireless model even when a CAN test uses only the protocol tester.

For CAN, FlexRay, ISO-TP and LIN, the extended runner copies the protocol tester's two NED files into the batch directory once and excludes unused packages from those simulator processes. The compiled tester library stays the same. At this revision the other 82 fixtures used the usual extended path. If a wired network gains a dependency, compare with the same command without `--wired-ned` and update the package selection in [run-extended](run-extended).

The [paired study](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51695277614) used one GitHub runner per mode. Each ran the previous command, two passes with the smaller NED set and the previous command again. Both settings excluded INET examples, showcases and tutorials. Wall time includes shared library preparation. The last column compares the means of the two passes for each setting.

| Mode | Previous wall seconds | Reduced NED wall seconds | Reduction |
| --- | ---: | ---: | ---: |
| Debug | 70.37, 70.72 | 62.99, 63.04 | 10.7% |
| Release | 35.21, 35.21 | 32.10, 32.02 | 9.0% |

All eight passes ran 197 fixtures without skips, matched the 272 verified runs by fixture and hit all 196 native compiler cache entries. Summed elapsed time for the 115 wired fixtures fell by 22.9% in debug and 16.5% in release. For the other fixtures the sum changed by less than 0.2%. Overall CPU time fell by 10.6% and 8.3%. Neither mode reached the 15% goal for full native wall time. These results cover warm native checks on the two runners, excluding framework setup, the main build and smoke checks.

## Worker order

A [warm run at 1ae8236](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51694706788) took 111.54 seconds in debug and 40.35 in release. Both modes hit all 335 compiler cache entries. These runs used different hosts from the paired study, so the times serve only as a scheduling input.

I replayed each mode's fixture durations by assigning the next fixture to the first free worker. Dividing total fixture time by four gives a lower bound if the durations stay fixed. Git order came within 0.4 seconds of that bound in both modes. Keep Git order. Actual timings can vary with contention and startup costs.

| Mode | Lower bound (s) | Git order (s) | Longest first (s) |
| --- | ---: | ---: | ---: |
| Debug | 110.91 | 111.28 | 111.61 |
| Release | 39.92 | 40.11 | 40.26 |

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

## SUMO startup with fewer network definitions

In a local extended debug profile of `SumoItsG5Intersection`, host creation accounted for 80 of 459 CPU samples. Of these, 69 were in building the module hierarchy, including 36 registering result recorders, and 11 were in initialization. The runner preserves host creation, recording and initialization. Wireless fixtures such as this one still load their usual networks.

Twelve SUMO session, mobility and control fixtures can omit wireless and visualization definitions. The `--wired-ned` option now uses a separate package list for these named fixtures, retaining the SUMO mobility and node modules. New SUMO fixtures default to the full path. If a fixture gains a dependency, compare with the same command without `--wired-ned` and check its entry in [run-test](run-test).

The local comparison ran three workers per mode, with debug and release running concurrently. Each variant had a warmup followed by three pairs with alternating order. The table gives medians of the sums across the 12 fixtures. Startup extends from simulator launch to the first simulation loop. Total worker time includes the instrumented runner, compilation and execution. Worker times overlap.

| Mode | Full startup s | Reduced startup s | Full worker s | Reduced worker s |
| --- | ---: | ---: | ---: | ---: |
| Debug | 14.23 | 8.98 | 24.01 | 18.55 |
| Release | 7.44 | 5.51 | 16.75 | 14.70 |

Each pass completed 70 simulation runs. Per-fixture counts and captured check lines, scalar and statistic records and vector samples matched across variants. Host load varied, particularly in the last debug pair. All three pairs in each mode showed lower summed startup and total worker times.

## Combined CAN and SUMO results

The [paired extended comparison](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51710092127) measured the [CAN range copies](model-performance.md#paired-can-simulation-times) and the smaller SUMO network definition set together against `aabf5fe`. Each runner warmed all fixtures, then ran the original, modified, modified and original variants in that order. All eight timed passes matched the 197 tracked fixtures, 272 verified runs by fixture, zero skips and 196 out of 196 native compiler hits. Earlier trials that warmed only the CAN fixtures had 105 misses on the first full pass and were excluded.

| Mode and CPU | Original wall s | Modified wall s | Mean reduction |
| --- | ---: | ---: | ---: |
| Debug, EPYC 7763 | 87.09, 87.81 | 85.20, 84.45 | 3.0% |
| Release, EPYC 9V74 | 35.27, 35.08 | 34.68, 34.61 | 1.5% |

Summed worker time for the 38 CAN protocol fixtures fell by 6.7% in debug and 2.0% in release. For the 12 selected SUMO fixtures it fell by 32.6% and 16.9%. The other 147 fixtures together stayed within 0.1% in each mode. Both pairs improved in each mode, though the overall changes fell short of the 10% debug and 5% release goals. These times exclude installing dependencies, building the main libraries and running smoke scenarios.

## Where startup time goes at `bf48325`

The two slow ITS-G5 fixtures spend a substantial fraction of their time constructing networks, attaching result recorders and finishing runs. This matters because a single simulator process can execute many configurations. For example, `GeoNetworkingGbc` executes runs 0 through 15 in the same process, rebuilding the network each time.

| Fixture | CPU samples | Network setup | Adding recorders | Simulation loop | Module finish |
| --- | ---: | ---: | ---: | ---: | ---: |
| GeoNetworkingGbc | 3,018 | 43.7% | 19.9% | 10.6% | 18.6% |
| DenmDissemination | 2,880 | 27.6% | 12.2% | 35.3% | 12.2% |
| SumoItsG5Intersection | 2,424 | 7.9% | 10.5% | 63.2% | 9.1% |

These exploratory local extended debug samples used OMNeT++ 6.5.0 and INET tree `a89dc9f`, at 300 samples per CPU second. Percentages include nested calls. SUMO also creates hosts during the simulation loop. Adding recorders therefore overlaps several phases and can exceed initial network setup time. Preserve host creation, all recorders and the full measurement windows when comparing builds.

For short FlexRay fixtures the largest cost was loading shared libraries. The dynamic loader appeared in 68.0% of 153 samples in `FlexRayActiveStarCollisionLevel` and 53.1% of 273 in `FlexRayActiveStarContention`. Loading network definitions accounted for 19.0% and 15.8%. The longer `FlexRayActiveStarCluster` spent 85.5% of 1,601 samples in the simulation loop. The short fixtures illustrate startup cost and cannot predict savings for every FlexRay configuration.

### Extracting fixtures together

The extended runner can invoke `opp_test gen` once for the selection. It moves the generated directories into each worker's usual private build location. A local comparison with separate invocations found 987 identical generated files across the 197 fixtures. Repeated names and unsupported basenames use individual generation. A failed batch retries the fixtures individually so the usual failure handling and diagnostics still apply.

The [paired extraction study](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51764672808) kept the original simulator and INET binaries. After a full warmup, each four-worker job ran individual extraction, batch extraction twice, then individual extraction. The times include the shared extraction step. All eight timed passes had 196 native compiler hits, 197 fixtures, zero skips and the same 272 verified runs by fixture.

| Mode and CPU | Individual wall s | Batch wall s | Mean reduction |
| --- | ---: | ---: | ---: |
| Debug, Xeon 6975P-C | 50.07, 49.39 | 46.87, 46.32 | 6.3% |
| Release, EPYC 9V45 | 29.03, 29.32 | 26.56, 26.80 | 8.6% |

### Loading INET

In an isolated local build, linking INET with `-Wl,-Bsymbolic-functions` let the linker resolve internal function references once. The dynamic loader still resolves references to external functions and data. For example, the debug library's relative relocation count rose from 8,610 to 318,450. Relative relocations need a base address adjustment without a symbol lookup.

Six alternating pairs per mode ran `bin/rodas` with `-u Cmdenv -h classes` after warming both libraries. The registered class listings were identical. Median CPU time fell from 425 to 252 ms in debug and from 282 to 210 ms in release. Every pair improved. These local startup checks used the same OMNeT++ libraries for each pair and did not execute simulation events.

### Checking results across the full selection

Local comparisons used the original and updated RODAS libraries with the same fixture inputs, run selections, seeds and recording settings. The updated variant included batch extraction and INET function binding in both modes. In debug it also loaded OMNeT++ libraries built with `-Og -D_GLIBCXX_ASSERTIONS=1`. The current CI flags are described in the [runner guide](README.md#continuous-integration).

All four passes completed 197 fixtures without skips and matched 272 verified runs by fixture. Within each mode, sorted scalar, statistic, parameter and configuration records matched for 196 fixtures. Vector event numbers, times and values matched for all 164 fixtures with recorded vectors. The remaining 32 successful simulations had no recorded vector series to compare. The negative coordinate fixture expects exit code 1 and a specific diagnostic. It passed that check in each variant and was excluded from the result-file comparison.

### Isolating the simulator build

The [debug simulator comparison](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51764750669) changed OMNeT++ compiler flags while keeping the cached extended INET and RODAS libraries, original per-fixture extraction and four workers. On one EPYC 7763, after a warmup the original binary took 84.06 and 84.92 seconds on either side of the two optimized passes at 56.07 and 56.33 seconds. Mean wall time fell by 33.5% and CPU time by 33.9%. Each pass matched all 197 fixtures and 272 verified runs with zero skips and 196 native compiler hits.

| Fixture | Original mean s | Optimized mean s | Reduction |
| --- | ---: | ---: | ---: |
| GeoNetworkingGbc | 12.88 | 5.10 | 60.4% |
| DenmDissemination | 12.43 | 6.27 | 49.6% |
| SumoItsG5Intersection | 8.55 | 5.24 | 38.8% |

These fixture times include initialization, event processing and finish. The measurements cannot attribute the entire reduction to host construction or result recording. The simulation inputs and the number of registered recorders were not tuning parameters.

### Combined warm suite

The [debug](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51766735350) and [release](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51767862585) comparisons kept the RODAS implementation from `3991269` fixed, including the out-of-line CAN copies. Each job restored the original and updated framework libraries, verified the selected binaries before each pass and used four workers on one runner. The updated variant ran batch extraction and the relinked INET library. Debug also used the optimized simulator.

After warming the full suite, each job ran the original settings, the updated settings twice, then the original settings again. All eight timed passes ran the same 197 fixtures without skips, matched the 272 verified runs by fixture and hit all 196 native compiler entries.

| Mode and CPU | Original wall s | Updated wall s | Mean wall s, original → updated | Reduction |
| --- | ---: | ---: | ---: | ---: |
| Debug, EPYC 7763 | 84.66, 84.50 | 48.63, 48.43 | 84.58 → 48.53 | 42.6% |
| Release, EPYC 9V74 | 34.35, 34.25 | 29.76, 30.80 | 34.30 → 30.28 | 11.7% |

CPU time fell by 43.4% in debug and 13.3% in release. Summed worker time for the 69 FlexRay protocol fixtures fell by 32.9% and 14.6%. Worker times overlap and exclude the shared batch extraction step. Native wall time includes that step and excludes framework builds, RODAS compilation and smoke checks.

Both modes exceeded the relative goals of 10% and 5%. Release met the 32-second target. Debug remained above 43 seconds on the EPYC 7763. The [runner comparison](ci-turnaround.md#runner-variation-on-the-same-revision) explains why absolute times need the CPU model alongside them. The [first extended run](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51765604622) rebuilt 30 CAN probes in each mode after the header change. Those first-run times are excluded here.

## Linker threads for native probes

Keep the linker's default thread count. Each of two hosted trials ran the extended suite four times per mode on the same runner. The [first trial](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51850087405) used the default on passes one and four and `-Wl,--threads=1` on passes two and three. The [second trial](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51850576155) reversed the order. The first trial's separate archive measurement failed after all four fixture passes completed.

Each cell gives the mean over two passes in seconds. Probe build time sums worker intervals, including cached compilation and linking. Native wall time includes simulator execution and counts overlapping workers once.

| Trial | Mode | Build default | Build one thread | Wall default | Wall one thread |
| --- | --- | ---: | ---: | ---: | ---: |
| First | Debug | 24.97 | 25.44 | 35.99 | 36.12 |
| First | Release | 22.93 | 21.80 | 30.37 | 29.83 |
| Second | Debug | 27.13 | 26.03 | 38.23 | 36.97 |
| Second | Release | 17.29 | 17.14 | 22.94 | 22.92 |

The debug difference changed direction. The release advantage fell from 0.54 s to 0.02 s. All 16 passes had 196 compiler hits, 197 passing fixtures, 272 verified runs and zero skips.
