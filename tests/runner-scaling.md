# Scaling RODAS verification

Four workers roughly halved the time spent on smoke checks in paired runs.
Splitting the native suite across more machines was less attractive. With two
runners the estimated debug time fell by 10%, while total runner time rose by
65%. Each machine had to set up its own environment.

Keep one runner per mode and isolate each fixture's probe. Give smoke checks
all four workers when they have the runner to themselves. Stock CI [shares
those workers with the focused
fixtures](ci-turnaround.md#scheduling-smoke-and-native-checks). Extended CI
[builds the common tester once](compiler-performance.md). Include setup,
compilation, native fixtures and reporting when comparing whole workflows.

## Study design

The [baseline](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51589663447) uses the 197 fixtures from `e63e559` with OMNeT++ 6.5.0 and extended INET in debug and release. Keep all smoke scalars, the profile 2 behavior and native verdict checks. Discard a timing if the command fails or a selection differs.

* On each of three hosts per mode, rotate one, two and four smoke workers. Compare paired elapsed times and choose a common setting only if the median saving reaches 15% in both modes. This study ran profile 2 separately for its stock diagnostic.
* Split native tests across two or three runners by previous durations. Assign the next longest fixture to the lightest group and use the median for a new fixture. Keep four workers per runner. Reconstruct the critical path and total runner seconds including setup for each runner. Require at least 20% shorter elapsed time in both modes for at most 50% more runner time. Compare against the actual single-runner control.
* Compare three pairs of four-worker runs of the fixtures that use RodasProtocolTester, alternating which approach runs first. Charge shared-library preparation to the shared variant. Keep separate simulator processes and fixture-specific probes. Require at least 10% median savings in both modes for additional library management.

These thresholds reflect the operational trade-offs of the project. The small samples screen for large improvements. Host differences, cache state and job queueing can obscure smaller effects.

## Selection and setup

The baseline passed 197 fixtures and verified 271 protocol runs per mode with zero skips. Native wall time was 184.20 s in debug and 64.30 s in release. The compiler cache hit 328 of 367 calls in debug and 329 in release. The trials started after both caches had been saved.

The [runner experiment](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51590519505) uses three independent Ubuntu runners per mode. Each host executes one trial of each smoke setting. Hosts 0 and 1 run the two-way partitions in opposite order relative to the three-way trial. Host 2 runs its third and then the original full selection. The [driver](https://github.com/mgonzalezlopezudc/rodas/blob/25722b5/tests/scale-study.py) uses elapsed times from the [prior warm run](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51582919972). The [probe experiment](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51590524574) runs independently.

## Smoke results

These measurements used up to four workers for the first eleven configurations, followed by profile 2. Current parallel runs queue all twelve scenarios. Each simulator writes to its own directory. The script prints logs in declaration order and waits for active runs on failure. Profile 2 still requires delivery on extended INET and a failed run with a specific diagnostic on stock INET. The default local command remains serial.

| Extended INET host | Serial s | Two workers s | Four workers s |
| --- | ---: | ---: | ---: |
| Debug 0 | 15.45 | 8.25 | 6.97 |
| Debug 1 | 11.18 | 6.74 | 5.23 |
| Debug 2 | 10.16 | 5.76 | 4.86 |
| Release 0 | 5.22 | 2.93 | 2.19 |
| Release 1 | 5.75 | 3.88 | 2.68 |
| Release 2 | 5.86 | 3.46 | 3.23 |

The median paired reduction from serial to four workers was 53.2% in debug and 53.4% in release. Two workers saved 43.3% and 41.0% respectively.

The [stock confirmation](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51591175854) on the subsequent `8922fa4` sources paired serial and four-worker runs three times per mode. Median times fell from 18.92 to 9.14 s in debug and from 4.13 to 1.75 s in release. Each run checked the expected profile 2 diagnostic.

## Runner count

Keep one native job per mode. Each partitioning covered the original 197 paths exactly once per mode, with no skips, the same per-fixture run counts and no compiler misses. Two runners cut release elapsed time by 26% but saved only 10% in debug and increased debug runner time by 65%. Three runners nearly doubled runner time in both modes.

| Mode | Runners | Native seconds by host | Estimated elapsed s | Total runner s |
| --- | ---: | --- | ---: | ---: |
| Debug | 1 | 84.0 | 138 | 138 |
| Debug | 2 | 56.2, 44.4 | 124 | 228 |
| Debug | 3 | 37.7, 30.5, 27.7 | 106 | 272 |
| Release | 1 | 59.8 | 122 | 122 |
| Release | 2 | 23.7, 28.9 | 91 | 171 |
| Release | 3 | 15.8, 19.9, 19.6 | 83 | 232 |

For each host, add native wall time to measured job time outside the trial step, then add four-worker smoke time on the first participating host. Elapsed time is the maximum across hosts. Runner time is the sum. The estimates exclude queueing, feature migration inside the trial step, and the final reporting job. The control ran on host 2, the two-way split on hosts 0 and 1, and the three-way split on all three. Unequal CPU speeds affect the estimates.

## Simulation CPU profiles

Google perftools 2.18.1 sampled local debug simulator stacks every 10 ms of CPU time. The launcher used the extended INET tree `a89dc9f`, the CI NED exclusions and each fixture's own seeds, runs and stop conditions. The four fixtures passed. Percentages count samples with a function anywhere on the stack, including its callees. They overlap and exclude probe compilation.

| Fixture | Samples | Frequent stack frames |
| --- | ---: | --- |
| Iso11898XlBerSweep | 5,112 | `CanBitTiming::buildFrameBitstream` 54.3%, `computeFrameDuration` 36.2% |
| Iso11898FaultInjection | 3,636 | `CanBitTiming::sampleFrame` 34.3%, `buildFrameBitstream` 33.7% |
| FlexRayLatestValueReception_1 | 1,729 | `FlexRayController::handleMessageWhenUp` 64.0%, `OscillatorBasedClock::scheduleClockEventAt` 54.9% |
| AutomotiveEventChainCanvasVisualizer_1 | 6,049 | `FlexRayController::handleMessageWhenUp` 76.8%, `ClockBase::checkScheduledClockEvent` 47.3% |

The canvas case exercises a detailed vehicle for 820 ms in each of four runs. FlexRay scheduling and INET clock invariant checks dominate the sampled stacks. No sample resolved to an event-chain visualizer method. That observation cannot rule out small drawing costs. Keep the clock checks enabled.

One candidate for a separate CAN model change is the arbitration bid in [CanPhy.cc](../src/rodas/physicallayer/wired/can/CanPhy.cc). It requests duration and wire bits separately. Exact timing in [CanBitTiming.cc](../src/rodas/linklayer/can/common/CanBitTiming.cc) constructs a bitstream internally after normalizing the payload. Any reuse would have to preserve normalization, timing estimates, injected faults and the receiver's independent observations. This CI change leaves the model intact.

## CAN trace volume

The XL sweep printed about 215 MiB in a local profile. Verbose INET dispatch logs included full byte arrays. The two CAN fixtures check the protocol tester's explicit standard-output verdict. In these fixtures alone, disabling event banners and setting module logging to warning level retains warnings, errors and verdicts. For a detailed trace, remove those two settings temporarily.

The [paired CAN trial](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51591530866) ran the two fixtures concurrently three times per setting after a warmup. The table gives median elapsed seconds including probe preparation and output checks. Temporary output across both fixtures fell from 313 MB in debug and 309 MB in release to about 36 kB in either mode.

| Fixture | Debug original | Debug quieter | Release original | Release quieter |
| --- | ---: | ---: | ---: | ---: |
| Iso11898XlBerSweep | 16.28 | 12.73 | 6.33 | 2.76 |
| Iso11898FaultInjection | 12.66 | 11.11 | 4.09 | 2.35 |

The sweep still completed all four runs and fault injection both runs in every trial. The [six negative controls](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51591876411) independently confirmed that both modes reject altered error rates, correlated decisions, an extra ACK, a short flag and early FD error timing with the expected diagnostics.

## Shared probe compilation

This earlier study covered 34 fixtures. The [follow-up with 137 tester builds](compiler-performance.md) supersedes its recommendation for extended CI. The first experiment rebuilt the shared library in a different directory each time, causing a cache miss. The [repeat with a stable path](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51591057729) warmed both strategies before the three pairs of timed runs. Each run checked the same 34 fixtures and matched their baseline verdict counts. All timed compiler calls hit the cache.

A shared library reduced compiler calls from 68 to 35, but median wall time changed from 35.47 to 35.38 s in debug and 12.24 to 12.05 s in release. These warm timings alone gave little reason to share the library.
