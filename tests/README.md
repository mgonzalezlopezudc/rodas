# Running RODAS checks

A simulation can finish successfully even if a packet misses its deadline.
Check the test verdict as well as the exit status. [How RODAS verifies its
models](../doc/project/guide/test-management.md) explains how to tell what a
pass establishes. Use [test status and quality](STATUS.md) to find the latest
recorded results, file classifications and open standards questions. The
[independent review reports](reports/README.md) trace findings and corrections
across reviews.

For every new or changed test, [classify its claims and record one independent review](quality/README.md#review-a-change). Use Terra 6.1 High for routine checks and Sol 6.2 Medium for complex ones. [Enable the pre-push hook](quality/README.md#before-pushing) once per clone and run `make check-python` before pushing. GitHub Actions checks the same records on pull requests and pushes to main.

From the repository root, load the [build environments](../README.md#build-on-linux) and run `make check`. This runs Python tests covering the native runner, historical feature migration, the automotive helpers, platform study definitions, FlexRay analysis, connected replay and SUMO building conversion. The [simulation checks](smoke) verify scalars in eleven configurations, then run profile 2. Stock INET must produce a clear diagnostic. The extended framework must deliver the warning to the receiver. These counts do not establish standards conformance.

## Running fixtures after local edits

With the extended INET build active, run these commands from the repository root. Rebuild RODAS in the selected mode after changing model code. The preview only needs Python and Git.

```bash
tests/run-changed --list
MODE=debug tests/run-changed --jobs 4
```

By default the comparison includes staged, unstaged and untracked files relative to `HEAD`. Use `--base origin/main` on a branch to include committed work. A fixture edit selects that fixture. Edits to shared CAN, FlexRay, ITS-G5, Wi-Fi or SUMO fixture inputs select the corresponding family. For example, changing `CanTestChecks.h` selects the CAN protocol fixtures and CAN unit tests because two unit tests also include that header.

The command skips documentation under `doc/`, Markdown and claim or review records. Deleting a fixture or changing a model, shared runner or unrecognized file selects all remaining native fixtures. This is a local shortcut. It assumes the existing family boundaries, runs with the full NED path and leaves the smoke, Python and CI selections unchanged. Run the full suite when introducing cross-family dependencies.

## Continuous integration

[GitHub Actions](../.github/workflows/verification.yml) runs on pull requests, pushes to main, manual dispatch and a weekly schedule. The Python job runs `make check-python` without building the simulator. By default, the debug and release jobs use stock INET 4.8.0 with OpenSceneGraph, OMNeT++ 6.5.0 and Ubuntu’s SUMO package. Each runs the feature migration tests, smoke checks and five focused fixtures covering brake commands, FlexRay recording, CAN filtering, LIN and ITS-G5 profile 1. Download the per-mode logs for simulation diagnostics.

After the native checks, release CI runs the [automotive comparisons](../examples/automotive/communications.md). Stock INET covers SOME/IP, Ethernet and diagnostics (phases 4 and 5). Extended INET also covers perception, protected braking and signal priority (phases 1–3). Both release jobs run [synchronization and J1939 transport](../examples/automotive/timing-transport.md) with `python3 examples/automotive/check_timing_transport.py`. Download `communications.log` in the release artifact to see the observations. A failed release job also uploads available scenario logs in `communication-run-logs`. To reproduce one phase locally after a release build, run `python3 examples/automotive/check_communications.py --phase 5` from the repository root.

Release CI also runs the [automotive extension comparisons](../plan/pending/automotive-network-extensions.md#reproduce-the-comparisons).
Stock and extended INET cover the wired gateways, policing, network management,
wake and recovery, trailer reconnection, import, Ethernet edge and backbone.
The extended job adds perception, authentication, freshness, the integrated
vehicle, dynamic signs, sidelink, independent CPM decoding and the
[46-run crossing comparison](../examples/automotive/perception/multi.md).
Download its `comparison.csv` from the `crossing-results` artifact. The decoder
uses six [pinned ETSI inputs](../_scripts/extension-asn.sha256). Keep the
full NED path for the edge and backbone examples, which use networks from
INET's examples and showcases.

Read `extensions.md` in the release artifact for each comparison's result
and the INET tree used. The checker output is in `extensions.log`, and the
`policing-results` artifact contains the summary and per-run rejection
tables. Failed jobs also retain available run logs and packet captures.
Some comparison scripts use temporary directories, so their console
output may be the only retained evidence.

Stock CI runs two smoke workers alongside two focused fixture workers. Extended CI gives all four workers to smoke and then to the full fixture suite. To run smoke locally, use `MODE=debug tests/smoke --jobs 2` or `MODE=release tests/smoke --jobs 4`. Omitting `--jobs` keeps serial execution. Each scenario writes to its own directory. Parallel runs include profile 2 in the queue and print logs in scenario order after the workers finish. On Bash 5.1 and later a free worker can take the next scenario as soon as any run finishes. Older versions wait for a specific process. See the [runner and simulation measurements](runner-scaling.md) and [CAN and FlexRay comparison](model-performance.md).

Every Monday at 03:17 UTC, the scheduled run checks every tracked native fixture on the default branch. To start the same suite manually, choose **Run workflow** and enable **Use extended INET** or run `gh workflow run verification.yml --ref main -f extended=true`. Both modes use the staged automotive framework in place of stock INET. They run the smoke checks and all tracked native fixtures, with four workers per mode. The extended native step skips INET examples, showcases and tutorials. It limits the network definitions loaded for wired protocols, unit tests and selected module and SUMO fixtures. One invocation of `opp_test gen` extracts the fixtures into separate directories. Simple probes reuse generated Makefile rules within each batch. Each fixture still compiles and links its own probe when needed. See [native performance](native-performance.md) for the command, measurements and how to diagnose a missing dependency. A failing fixture leaves the job failed and lets the remaining fixtures run. The `native.log` artifact groups diagnostics by fixture.

Extended debug CI builds OMNeT++ and four INET clock source files with `-Og` and explicit libstdc++ assertions. The [clock measurements](model-performance.md#extended-debug-clock-build) cover the effect on FlexRay and the full suite. Use the ordinary local debug build for source-level stepping because the optimizer can inline calls and remove local variables. RODAS keeps its usual compiler flags in both modes.

In both extended modes, the linker resolves calls to functions defined within INET when it builds the library. Those internal calls cannot be redirected by loading another library with the same function names. Stock CI and ordinary local builds retain their original linking behavior. See the [startup measurements](native-performance.md#where-startup-time-goes-at-bf48325).

Both suites use the INET 4.8.0 package list and OMNeT++ build scripts. They share the release simulator. The extended debug simulator has its own cache key. The INET libraries have their own cache per source tree. The jobs use cached frameworks and the INET protocol test library only for matching revisions, mode, runner image, architecture, workspace path, compiler, linker and package versions. The weekly Ubuntu snapshot records a fingerprint of the installed environment so the downloads can start during installation. CI verifies the fingerprint after installation and discards incompatible files before using any binaries. Separate compiler caches cover framework rebuilds and RODAS including probes. On a new staged revision, ccache can reuse individual objects from the previous extended revision after checking the compiler and inputs. Successful simulation jobs save caches on pushes to main and extended runs on main. The extended cache key includes the staged Git tree, the additional compiler and linker flags and, in debug mode, the clock build rules. Bump the framework cache key version when changing build flags or feature selection.

When extended debug restores OMNeT++ but misses both the INET library and the dependency compiler cache, it builds INET with a precompiled header. CI saves the finished library for reuse. This path produces no dependency compiler archive. With a matching compiler archive, CI continues to use ccache for incremental builds. The [build study](ci-turnaround.md#cold-inet-compilation) describes the trade-off.

The release job on main saves Ubuntu package lists and archives for the current ISO week, runner image, architecture and installer scripts. Both modes install dependencies and SUMO while fetching the pinned framework sources. The build waits for all three operations to succeed. A missing or incomplete snapshot falls back to the Ubuntu mirror.

After restoring a compact fallback RODAS compiler cache, a job eligible to save a new snapshot does so only after five or more compiler misses across the build and fixtures. Smaller changes may compile again on the next run. This limits the space spent on nearly identical archives. A job with no snapshot or a legacy archive can populate the compact cache immediately. Before saving, CI removes RODAS compiler entries unused for an hour. See [the archive measurements](ci-turnaround.md#overlapping-setup-and-cache-restoration).

Run `python3 tests/benchmark-replay.py` to reproduce the replay benchmark artifact on Linux. It times parsing a synthetic log with 4,000 commands, including serial wrap, and records process CPU time, elapsed time and peak resident memory through parsing. Compare timings only when the input and parsed output hashes match and the machines have comparable load. This measures the replay parser, excluding simulation and HTML generation. See the [script profiles](script-profiles.md) for measurements on saved simulation results.

### Waiting for verification runs

Use `gh run list -w verification.yml` to find the run IDs. When waiting for several experiments, run the following command from this checkout with an authenticated GitHub CLI.

```bash
_scripts/ci-wait 51770565283 51770692236
```

The command prints status changes and stops checking each completed run. It waits for all the listed runs and exits with 0 for all successes, 1 for any other conclusion or 2 for a lookup or usage error. An attempt started after a run was removed from the queue needs a new invocation. Use `gh run watch RUN_ID --compact` for individual step diagnostics.

The default interval is two seconds **between requests**. Two active runs are each checked about every four seconds. This keeps the total to about 30 requests per minute per invocation. Use `--interval 15` for long builds or a shared API budget. This shortens the delay in noticing completion without changing the jobs.

For a batch of recent runs, use `_scripts/ci-wait --recent ID ID …`. Each
poll checks all pending IDs against the latest 30 repository runs in one
request, so four active runs can all update every two seconds. If any ID
is missing, subsequent polls use individual lookups for the rest of the
session. A single remaining run always uses a direct lookup. The same
request interval applies throughout.

### Reading the performance summary

If a run took longer, first find the phase that grew on a comparable run. Use
the measurements below to investigate that phase. The studies used different
revisions and fixture counts, so adding their percentage improvements would
give a misleading total.

| Slow phase | What to check first | Measurements |
| --- | --- | --- |
| Runner setup | Ubuntu downloads and framework cache hits | [CI turnaround](ci-turnaround.md) |
| Compilation | Misses by fixture family and changes to shared headers | [Compiler cache](compiler-performance.md), [incremental builds](incremental-builds.md) |
| Smoke checks | Scenario times and worker count | [Runner scaling](runner-scaling.md) |
| Native fixtures | Startup time, worker balance and event execution | [Native performance](native-performance.md) |
| CAN or FlexRay simulation | Sampling, bus occupancy and slot scheduling | [Model timings](model-performance.md), [event scheduling](occupancy-scheduling.md) |
| Replay or analysis | Parser cost and reuse of checked exports | [Script profiles](script-profiles.md) |

After all checks pass, the run summary compares elapsed time, CPU time, peak resident memory and compiler cache hits with the last successful main baseline. Download the `performance` artifact for the commit and raw measurements. The build figures cover RODAS compilation. Use [the turnaround report](ci-turnaround.md#workflow-wall-time) to include runner wait, installation, cache restores and final reporting. Peak memory is the largest process RSS, so parallel workers can use more memory together.

Stock and extended runs keep separate baselines. A dash means no comparable value is available. The framework key and framework cache status must match. Build, smoke and native checks compare their inputs independently. Each fingerprint covers the command and NED exclusions. Build also tracks source files and build rules. Both simulation phases track the launcher, network definitions and scenario inputs. Smoke tracks its check script and native tracks fixtures, support files and runner code. For example, changing a fixture preserves the smoke comparison. Compiler hit totals cover both build and native work and require both to match. Compare runner CPU models in the summary when interpreting timing variation. For the connected replay, identical input must produce identical output before timing comparisons proceed. A mismatch fails the report. Timing changes alone are advisory because runner load varies.

The setup row measures elapsed seconds from the start of the framework fetches and Ubuntu installation through the wait for packages. It includes the RODAS compiler cache restore and any framework restores started during installation. It counts overlapping work once and excludes the Ubuntu archive download, later restores and framework builds. Each verification artifact contains the measurements in `setup.json`.

A package `hit` means the cached installation succeeded. A `miss` means the runner downloaded a fresh snapshot. A `fallback` means installation from the snapshot failed and the mirror retry succeeded. The compiler column distinguishes an exact key, a fallback prefix and a miss. See `build-compiler.log` for the individual RODAS object lookups and `native-compiler.log` for fixture compilation. An exact archive can still lack a particular object. The [setup comparison](ci-turnaround.md#choosing-a-package-list) explains why the full dependency list is used even on warm runs.

The artifact keeps up to 12 earlier distinct commits, newest first. Reruns replace the sample for that commit. The summary flags a sustained slowdown when the last two matching commits each take at least 20% longer than the median of at least three earlier matching commits. For setup, the package and compiler cache states must also match. Older records without setup data are skipped for that comparison. This threshold is a review aid. Check the compiler hit rates and rerun before attributing a change to the code.

Four workers can each spend one second running a fixture in the same second of
wall time. Compare worker seconds to see where the suite spends time. Extended
summaries group fixture times by directory, using the protocol name under
`tests/protocol`. They show the median and 90th percentile (P90) across
fixtures in each family. P90 uses the nearest rank, so it equals the maximum
for fewer than ten observations.

With three or more matching warm commits, the summary also shows the median and P90 of native wall time and the fraction of native compiler calls served from cache across those commits. Small samples are sensitive to a single slow runner.

For a gradual change, the summary also compares median native time across two groups of three distinct commits. It takes the six most recent matching samples including the current commit. Each must have the same runner CPU model, workload and native inputs, with at least 95% native compiler cache hits. A rise of 10% or more prompts a review. For example, a median of 55 seconds after 50 seconds triggers the notice. With fewer than six matches the summary reports the sample count for a warm run. Different hosts of the same model can still vary. These notices do not fail CI.

## Native fixtures

Build matching OMNeT++, INET and RODAS modes. Protocol fixtures also need the INET protocol test library. For example, with debug INET already built, run the following commands.

```bash
make -j4 MODE=debug
make -C "$INET_ROOT/tests/protocol/lib" -j4 MODE=debug
MODE=debug tests/run-test tests/unit/BrakeCommand_1.test \
    tests/module/FlexRayBufferRecording_1.test \
    tests/protocol/can/Iso11898AcceptanceFilter.test \
    tests/protocol/wifi/itsg5/ItsG5Profile1.test
```

The runner isolates generated probes for each fixture. It defaults to debug because OMNeT++ removes ASSERT checks in release builds. Use `MODE=release` for a release smoke run.

Add `--batch-generate` after `--jobs 4` to share the extraction step. Repeated basenames, names requiring conversion to a C++ identifier and failed batch extraction fall back to individual generation. Each fixture still runs in a fresh process. Batch extraction counts toward overall wall time. Individual timings begin when a worker takes the fixture, so the generation phase measures moving its files into place. Omit the option to profile individual extraction.

Extended CI saves `durations.jsonl` in each verification artifact. To record the same elapsed times locally, use `tests/run-test --jobs 4 --durations durations.jsonl FILE.test ...`. To start previously slow fixtures first, use `tests/run-test --jobs 4 --longest-first durations.jsonl FILE.test ...` with timings from the same mode. Only successful times influence the order. The supplied selection controls membership and repetitions. See the [CI turnaround measurements](ci-turnaround.md).

For a phase breakdown, run `tests/run-test --jobs 2 --profile timings.jsonl FILE.test ...` with Bash 5 and a new output path. Each line identifies one fixture, its exit status and elapsed seconds. The profiler measures generation, probe build, time from launch to the first simulation loop, and time inside completed loops. Missing markers leave phases unknown. Process startup, teardown and verdict checks mean the phases need not sum to elapsed time. The wrapper adds overhead, so compare worker counts with profiling disabled. See the [native fixture study](native-performance.md).

Run the CI selection with `make check-focused MODE=debug JOBS=2` after building the libraries.
For repeated edits to the same five fixtures, try the faster startup option.

```bash
make check-focused MODE=debug JOBS=2 FAST=1
```

This reuses the extended runner’s batch generation, shared tester, launcher
arguments and build rules. It skips INET examples, showcases and tutorials
and loads fewer network definitions for wired fixtures. Each fixture still
runs in a separate simulator. Use the ordinary command after changing
network dependencies or when investigating a missing type.

In a [paired stock INET trial](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51979908576),
the median of six warm runs per setting fell from 3.92 to 2.68 seconds
in debug and from 2.13 to 1.63 seconds in release. The first run with
`FAST=1` compiled the shared tester and took 5.84 and 5.39 seconds
respectively. The savings depend on reusing compiled objects with ccache.

For a custom selection use `tests/run-test --jobs 2 FILE.test ...`. The runner defaults to one worker. Use `--jobs 2 --keep-going` to finish the full selection. By default, after a failure it stops scheduling fixtures, waits for active tests and prints each fixture’s output together. Each probe builds in a disposable directory with a stable path so ccache can reuse debug objects. If the directory exists, the runner uses a fresh temporary path and leaves the existing one untouched.

For a fixture with several runs, use `--runs` to select one run or a contiguous range. Otherwise the runner uses the fixture's selection. Declare at most one `-r` in `%extraargs`. For a numeric run or contiguous range the runner checks the number and order of all run headers. All `opp_test` output expectations still apply. A subset can fail if the fixture requires messages from omitted runs.

```bash
tests/run-test --runs 0..4 tests/protocol/itsg5/GeoNetworkingShb.test
tests/run-test --runs 0..3 tests/protocol/itsg5/CamCongestionFeedback.test
tests/run-test --runs 0 tests/protocol/itsg5/ItsG5EndToEnd.test
```

For a numeric selection, declare a one-line completion marker in `%contains: stdout` and emit it only after the required checks finish. One marker applies to every run. When each run has a different marker, list them in the original run order. For example, [the filtered exchange test](module/PacketExchangeCanvasVisualizer_2.test) expects layer 1 in run 0 and layer 0 in run 1. Each selected run must emit its own marker exactly once. A Cmdenv log prefix ending in `|` is allowed. A fixture expecting an error on stderr can omit the stdout marker.

For fixtures expecting a `PROTOCOLTEST` pass, the named verdict takes precedence over other stdout messages. The runner requires exactly one accepted PASS in each selected run. A conflicting FAIL, an unexpected PASS or a verdict before the first run header fails the check. A successful simulation exit alone can hide a missed deadline. For example, on stock INET the first five single-hop broadcast runs pass, but run 5 misses the packet drop expected at 51 ms. Run 6 requires profile 2 and stops during initialization. The original extraction report counted the six completed simulations as six passing tests.

The [RODAS protocol tester](protocol/support/RodasProtocolTester.cc) extends the stock tester for fixtures that observe packet signals such as `linFrameReceived` and the OCB retry signal `retryLimitReached`. The unmodified INET protocol tester subscribes to those names as scalar signals and ignores their packet values. The extension forwards those packets to the same matcher. The stock tester still handles standard packet signals and scalar values. The [Vanetza driver](protocol/itsg5/vanetza-interoperability.md) uses the same fixture runner for a bidirectional exchange with an external peer.

### Completing an observation window

Use `RodasProtocolTester` for timed `meanwhile` checks and ordered observation windows. Declare one tester in the top-level network, including when several instances of the same cluster participate. The tester rejects a simulation that finishes with a guard timer still pending. For example, seeing one transmission by 2 ms cannot establish that exactly one occurs within 3 ms. A second transmission could still arrive.

An ordered `never`, `atMostOnce` or count step with a positive `.within()` must resolve before shutdown. Reaching the minimum count early does not settle a bounded count. An untimed watch may last until shutdown, but a timed step following it still needs its own observation window.

The duration in `.within()` starts when the program reaches the guard. For a window measured from simulation start, put the guard before the first ordered event. Allow enough simulation time for the last window to close. The [controller test](protocol/can/Iso11898ControllerDecisions.test) illustrates this boundary. Stopping at 2,999 µs leaves the window open. At 3,000 µs the guard timers run before the time-limit event.

## Framework regression checks

The [extended framework](../README.md#extended-framework) provides the OSG classes, junction tracking, OCB, admission and NGV support required for these fixtures. From the RODAS root after building the matching protocol library, run the following in Bash.

```bash
export MODE=release
tests/run-test tests/misc/sumo/Sumo{Road,Traffic,TrafficLight}OsgVisualization.test \
    tests/misc/sumo/SumoPhysicalEnvironment.test \
    tests/module/WireJunctionTransmissionTracking_1.test \
    tests/unit/Ieee80211Ofdm10MHzBandwidth_1.test \
    tests/protocol/wifi/itsg5/*.test \
    tests/protocol/itsg5/{GeoNetworkingShb,GeoNetworkingDccNet,CamCongestionFeedback,ItsG5EndToEnd}.test
RODAS_MODE="$MODE" python3 tests/misc/sumo/check-followup-showcases.py "$(mktemp -d)" --with-osg
```

The selection includes three Wi-Fi controls that already passed on stock INET. The SUMO comparison checks both TraCI and embedded operation with and without the QuadTree cache.

## Scenario checks

The [SUMO instructions](misc/sumo/README.md) cover both backends and the neighbor cache control. The connected, merge and platform architecture checks default to debug. To run the architecture comparison in release mode, use a fresh output directory.

```bash
RODAS_MODE=release python3 examples/automotive/platform/check.py --results "$(mktemp -d)/architecture"
```

The campaign records the selected mode and hashes of the simulator and libraries. The repetition check uses release explicitly. Scripts with a `--debug` option retain their own command-line selection.

## Standalone verification

To run the entire native selection and keep going after a failure, build the release libraries, including INET's protocol test library, and run from the RODAS root.

```bash
git ls-files -z 'tests/*.test' | MODE=release xargs -0 -n1 tests/run-test
```

The command returns a nonzero status if any fixture fails. It keeps all run selections and expectations intact.

Use the [extended framework](../README.md#extended-framework) for full coverage. The [NGV receiver test](protocol/wifi/itsg5/ngv-ppdu.md) needs the CRC failure signal. Prepare a fresh tree if your previous build predates this signal. The SUMO follow-up additionally needs `--with-osg` and the QuadTree comparison enabled. Use normal Python for the scenario scripts. Several explicitly reject `-O` because it removes the comparisons.

The [historical migration test](misc/featurestate/test_itsg5_upgrade.py) uses a [reduced feature registry](misc/featurestate/features.xml) in a temporary project.
