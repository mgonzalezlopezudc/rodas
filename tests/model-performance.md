# CAN and FlexRay simulation cost

A FlexRay controller has nothing to send in a slot. Can it skip the clock
event at the slot's action point? In an early trial, doing so changed which
host received a frame first. The answer depends on what the other controllers
can send in that slot.

The [CPU profiles](runner-scaling.md) identified frame construction and
scheduling as major costs in four simulations. RODAS avoids repeated work
within a frame or slot in two ways.

- The CAN PHY requests the fully stuffed wire image when it computes frame duration. Exact timing shares that image with the PHY. Estimated durations still use the selected formula, and the PHY still receives exact bits for error handling. The encoder handles payload padding and truncation once.
- FlexRay skips one clock event per controller in each static slot that no node can transmit in. The schedule marks a slot as assigned if any node has a transmit buffer on either channel in any cycle. All controllers retain the action point in assigned slots, including receivers and nodes transmitting null frames. Slot boundaries, reception and clock measurements remain active. Event numbers can change because empty action points no longer run.

## Why the whole cluster matters

A [per-node trial](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51604116096) failed `FlexRayActiveStarRuntimeIsolation` in both modes. Controllers without a frame queued their slot ends earlier than transmitting controllers. That changed which host received a frame first at 115 µs, starting the isolation check before both deliveries had completed. The cluster-wide decision keeps the original scheduling sequence for assigned slots. The test still checks the original ordering.

## Comparison

The [paired trial](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51604747749) compared baseline `5eb68c9` and the model sources from `7ed1a9a` with extended INET on one GitHub Actions runner per mode. The [experiment script](https://github.com/mgonzalezlopezudc/rodas/blob/375a68b/tests/measure-model) ran four fixtures concurrently, warmed each build once and alternated which build went first in four pairs. Times are median elapsed seconds from the simulator's run marker to its finish marker, summed across runs of each fixture before taking the median. They exclude compilation and startup. Shared runner load can affect the measurements.

| Fixture | Debug before → after (s) | Reduction | Release before → after (s) | Reduction |
| --- | ---: | ---: | ---: | ---: |
| Iso11898XlBerSweep | 16.697 → 11.298 | 32.3% | 2.728 → 2.342 | 14.1% |
| Iso11898FaultInjection | 13.866 → 12.681 | 8.5% | 2.374 → 2.264 | 4.7% |
| FlexRayLatestValueReception_1 | 6.527 → 5.735 | 12.1% | 0.914 → 0.808 | 11.6% |
| AutomotiveEventChainCanvasVisualizer_1 | 20.427 → 17.435 | 14.6% | 2.753 → 2.121 | 22.9% |

Fault injection was slower in one of four pairs in each mode. Treat its improvement as less certain. The figures describe these simulations only. They do not predict total CI time or savings in clusters where every static slot is assigned.

Within each mode and fixture, the sorted scalar, statistic, field and bin records matched across both builds and all ten executions, including warmups. Run selections and CAN protocol verdicts also matched. These comparisons aggregate records across runs and cannot establish event ordering. The [extended checks](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51604738269) passed all 197 fixtures in both modes, including the isolation and action-point checks. Each mode verified 272 runs.

## CAN sampling and FlexRay dynamic slots

The [follow-up profiles](incremental-builds.md#remaining-simulation-costs) identified two operations repeated throughout long simulations.

- The CAN receiver used a binary search for every sample. It now keeps the index of the first bit boundary strictly after the sample. For example, a sample exactly at the start of bit 5 reads bit 5. The index can move in either direction and advances past coincident boundaries. Samples at or beyond the end of the waveform still see recessive idle. The sampler also reserves space for bit starts, bit ends and sampled levels.
- The FlexRay controller uses the arrival clock time of a delivered clock event, as guaranteed by INET's `IClock` contract. It captures the time before channel A can reschedule a shared timer. A PHY indication still reads the clock and uses that reading both to locate the minislot and to schedule the next boundary. While channels share a timer the controller has no dynamic transmit buffers, so it skips the buffer lookup. Both channels still emit their slot IDs.

### Paired simulation times

The local comparison used RODAS `9a68e99` as the baseline, OMNeT++ 6.5.0 and extended INET tree `a89dc9f`. Each batch ran the four fixtures concurrently with their default run selections. After one warmup per build, four pairs alternated which build ran first. Times are medians of the simulation phases reported by `tests/profile-simulator`, summed across the runs of each fixture. The percentage compares the two medians. Startup, compilation and result comparison are excluded.

| Fixture | Debug seconds | Reduction | Release seconds | Reduction |
| --- | ---: | ---: | ---: | ---: |
| Iso11898FaultInjection | 15.311 → 11.993 | 21.7% | 2.193 → 1.770 | 19.3% |
| AutomotiveEventChainCanvasVisualizer_1 | 25.669 → 24.655 | 3.9% | 4.138 → 3.964 | 4.2% |
| FlexRayLatestValueReception_1 | 4.982 → 4.780 | 4.0% | 0.671 → 0.654 | 2.6% |
| Iso11898XlBerSweep | 12.720 → 12.562 | 1.2% | 2.171 → 2.155 | 0.8% |

Fault injection improved in every pair. The event-chain improvement was smaller, with one release pair essentially tied. The XL sweep and release latest-value results varied in direction. Four pairs on one machine give limited evidence for those smaller changes. These measurements cover the combined changes and do not estimate total CI savings.

All ten executions per fixture and mode matched on run selection, reported CAN verdicts, sorted scalar and statistic records, and recorded vector event numbers, times and values. The canvas fixture disables vector recording by default. A separate release comparison enabled `**.dynamicSlot*.vector-recording` for all four canvas runs. All 12 populated channel A slot vectors matched. Channel B had no samples in this scenario. The latest-value fixture recorded both channels.

A separate debug build compared the CAN cursor with `std::upper_bound` at each sample and the FlexRay scheduling time input with a fresh `getClockTime()` reading before each dynamic timer scheduling call. All 38 CAN and 69 FlexRay protocol fixtures passed across 121 runs. The comparison code was excluded from the timings and production builds.

## CAN XL encoding

The CAN XL sender now computes the frame CRC over the control bits first, then continues with one table lookup per normalized payload byte. Each entry applies eight steps of the same most-significant-bit-first polynomial. The sender expands the bytes into the wire image after computing the CRC. The receiver still verifies the actual sampled bits with the bitwise algorithm.

Two shared helpers also changed. Classical CAN, FD and XL expand payload bytes into a pre-sized buffer. FD and XL copy complete fixed-stuffing groups and append the complement of the group's last bit. A group that ends exactly at the end of the field still gets its stuff bit.

### Local comparison with 5269472

Both CAN fixtures exceeded the 10% target in each mode. They ran concurrently with default selections on OMNeT++ 6.5.0 and extended INET tree `a89dc9f`. Each mode used one warmup per build followed by four pairs in alternating order. The table compares median simulation times. One debug pair was interrupted by a runner edit and repeated in full. All completed pairs favored the new encoder. Run selections, CAN verdicts, sorted scalar and statistic records, and recorded vector event numbers, times and values matched, including warmups.

| Fixture | Debug seconds | Reduction | Release seconds | Reduction |
| --- | ---: | ---: | ---: | ---: |
| Iso11898XlBerSweep | 12.308 → 6.999 | 43.1% | 2.052 → 1.460 | 28.9% |
| Iso11898FaultInjection | 11.552 → 8.309 | 28.1% | 1.613 → 1.326 | 17.8% |

The measurements cover the combined encoder changes. The earlier four-fixture comparison used a different concurrent workload, so compare only within each table.

A separate debug build checked every expanded payload, fixed-stuffed bit vector and fixed-stuff count against the previous loops. It also recomputed the XL frame CRC over the full bit sequence. All 38 CAN protocol fixtures passed across 49 runs. The XL sweep covers payload lengths 1 through 2,048. These comparisons were excluded from the timed builds.

## Idle FlexRay minislots

Keep the existing dynamic boundaries. In a separate release comparison of the event-chain canvas fixture, enabling `**.dynamicSlot*.vector-recording` produced 414,348 channel A observations across four runs. All 12 populated vectors matched the baseline in event number, time and slot ID. There were no channel B samples in this scenario.

Even with no local frame to send, a slot advance is observable. `FlexRayStaticDualChannel` checks exactly 219 slot indications per channel. A PHY indication can also separate the channels during a slot, as exercised by `FlexRayDynamicDualChannel`. Skipping ahead to a transmit opportunity would lose observations and could change the slot in which a reception starts. The controller already shares one timer between two eligible idle channels until a PHY indication arrives. The single-channel canvas workload cannot benefit from further pairing.

## Updated debug profiles

Google perftools sampled the simulation process every 10 ms of CPU time with the new encoder, the same extended INET build and each fixture's normal run selection. All nine fixtures passed. Compilation ran concurrently for some profiles, so use the shares to locate work and the paired trials above for timing. Stack shares include callees and overlap.

| Fixture | Samples | Stack observation |
| --- | ---: | --- |
| AutomotiveEventChainCanvasVisualizer_1 | 4,554 | Oscillator clock scheduling 67.0%, dynamic boundaries 51.6% |
| AutomotiveEventChainCanvasVisualizer_2 | 1,332 | Oscillator clock scheduling 58.9% |
| Iso11898FaultInjection | 1,791 | CAN frame sampling 47.9% |
| Iso11898XlBerSweep | 1,104 | Received bitstream validation 26.3% |
| FlexRayLatestValueReception_1 | 766 | Oscillator clock scheduling 48.8% |
| DenmDissemination | 1,210 | Radio self-message handling 12.1% |
| GeoNetworkingGbc | 1,225 | Layered protocol message handling 8.4% |
| GeoNetworkingOrientedGbc | 772 | Layered protocol message handling 4.5% |
| SumoItsG5Intersection | 812 | SUMO host creation 17.4% |

## CAN XL receiver validation

The receiver now allocates space once for the fixed-stuffed region and writes each decoded bit directly into that buffer. Its size is bounded by both the expected field length and the remaining samples. The receiver still checks for truncation as it reads. For example, a bad preface CRC followed by a truncated payload still reports the preface failure at its original wire position. Frame CRC verification remains bitwise and uses only received bits.

The local baseline was `ba3a06f` with OMNeT++ 6.5.0 and extended INET tree `a89dc9f`. Both fixtures ran concurrently with default run selections. After one warmup per build, four pairs alternated which build ran first. The table compares median simulation times, excluding compilation and startup.

| Fixture | Debug seconds | Reduction | Release seconds | Reduction |
| --- | ---: | ---: | ---: | ---: |
| Iso11898XlBerSweep | 6.667 → 5.662 | 15.1% | 1.392 → 1.226 | 11.9% |
| Iso11898FaultInjection | 7.856 → 7.286 | 7.3% | 1.179 → 1.071 | 9.1% |

All pairs favored the new loop. Only the XL sweep cleared 10% in both modes. A trial decoding groups of ten improved the sweep by 14.0% in debug and 12.7% in release. The simpler per-bit loop kept the original check order without a separate path for the preface ending inside a group. Four pairs on one machine cannot establish which loop is faster across hosts.

Run selections, verdicts, sorted scalar and statistic records, and recorded vector event numbers, times and values matched across all ten executions per fixture and mode. A separate local comparison matched error type, bit index and the recessive reserved-bit flag against the baseline for 117,152 inputs. It covered all payload lengths from 1 through 2,048 bytes, varied the number of recessive bits before DL1, and included truncated, extended, flipped, nonbinary and multiple-error inputs. The same cases passed with AddressSanitizer and UndefinedBehaviorSanitizer enabled for the validator and comparison driver.

In separate debug profiles, validation accounted for 17.0% of 725 XL sweep samples and 7.6% of 876 fault-injection samples. Frame sampling remained the largest CAN timing cost in fault injection at 49.7%. These shares include callees.

## CAN receiver sampling

In a fresh debug profile of `d09bb53`, `sampleFrame` accounted for 49.3% of 896 fault-injection CPU samples, including callees. Three changes reduce repeated work inside that function.

- Each receiver clock computes the sample offset and bit duration once from its rounded time quantum. The nominal and data clocks keep separate values.
- The receiver finds falling edges between the previous and current sample as needed. This removes the per-frame list of falling edges.
- When the next wire bit starts exactly at the receiver's bit start and the sample is strictly inside that bit, the receiver reads its level directly. A transition at that instant needs zero correction. The condition is checked again for every bit. A sample exactly on the next boundary takes the general path, which selects the new level.

### Timing and equivalence

Both fixtures ran concurrently on the same machine with OMNeT++ 6.5.0 and extended INET tree `a89dc9f`. Each mode used the default run selections, a warmup per build and four pairs in alternating order against `d09bb53`. Times are medians of simulation phases summed across each fixture's runs. Compilation and startup are excluded.

| Fixture | Debug seconds | Release seconds |
| --- | ---: | ---: |
| Iso11898FaultInjection | 7.625 → 5.377 | 1.130 → 0.859 |
| Iso11898XlBerSweep | 5.714 → 5.884 | 1.254 → 1.274 |

Fault injection improved in all eight pairs. The median fell by 29.5% in debug and 24.0% in release. An earlier trial with on-demand edge detection and precomputed clock intervals alone reduced the medians by 10.7% and 8.5%. The aligned-bit check cleared the 10% target in both modes. In a separate debug profile the sampler appeared in 33.5% of 716 CPU samples, including callees.

The XL sweep is a control. Its bus leaves nominal sampling, ACK timing and receiver trailer sampling disabled. The fault-injection networks enable ACK timing and exercise the sampler. With both fixtures running concurrently, the XL sweep medians rose by 3.0% in debug and 1.7% in release. A separate four-pair repeat of the sweep alone gave 5.649 → 5.667 seconds in debug and 1.248 → 1.265 seconds in release, increases of 0.3% and 1.3%. These small differences remain unexplained. The measurements support a gain for fault injection only.

Across both workloads, run selections, protocol verdicts, sorted scalar and statistic records, and recorded vector event numbers, times and values matched, including warmups.

A separate local driver compared 22,400 frame cases with the baseline at 1 ps and 1 ns resolution. It covered Classical CAN and CAN FD with both identifier widths, FD with and without bit rate switching, and CAN XL. The receiver-to-transmitter rate ratios were 0.4, 0.87, 0.999, 1, 1.001, 1.13 and 2.1. The extreme ratios stress boundary handling. They do not represent expected hardware drift.

The driver compared the index, level, correction and timestamp for each of 4,421,509 samples. It also checked the error type, bit index, reserved-bit flag, error flag time and ACK start time for every frame. All records matched. The comparison also passed with AddressSanitizer and UndefinedBehaviorSanitizer enabled for the sampling code and driver.

## CAN transmit offsets during reception

The receiver now validates transmit rates and computes the nominal and data bit periods once per frame. Each bit start still rounds its absolute time from the start of frame. Adding rounded durations instead could accumulate an error over a long frame. The public single-offset calculation uses the same formula.

The [sampling comparison](#timing-and-equivalence) was repeated against `1ae8236` on one local host. The table shows median simulation seconds across four alternating pairs after a warmup per build. Each fixture ran alone. A release fault-injection series was interrupted and repeated from its warmup.

| Fixture | Debug before → after | Release before → after |
| --- | ---: | ---: |
| Iso11898FaultInjection | 5.346 → 4.894 | 0.840 → 0.820 |
| Iso11898XlBerSweep | 5.720 → 5.664 | 1.269 → 1.222 |

Fault injection improved in all eight isolated pairs. The median fell by 8.5% in debug and 2.5% in release. When the two fixtures ran concurrently, fault injection improved by 3.7% and 4.8% but the XL sweep took 2.0% and 0.5% longer. The small XL differences changed direction between experiments. Treat the gain as specific to fault injection.

The completed comparisons matched run selections, verdicts, scalar and statistic records and recorded vector events, times and values. The same 22,400 frame cases at 1 ps and 1 ns produced identical validation results and 4,421,509 identical sample records, including under AddressSanitizer and UndefinedBehaviorSanitizer.

## Debug CPU profiles after CAN period reuse

At `e8f62da`, Google perftools sampled the simulator on a local Linux host with OMNeT++ 6.5.0 and extended INET. The five fixtures passed with their default run selections. The profiles include startup and exclude separate processes such as SUMO. Each percentage counts samples whose stack contains that function, including callees. Stacks overlap, so the percentages cannot be added.

| Fixture | Samples | Functions on the stack |
| --- | ---: | --- |
| AutomotiveEventChainCanvasVisualizer_1 | 4,809 | OscillatorBasedClock::scheduleClockEventAt 67.3%, FlexRayController::scheduleDynamic 47.7% |
| FlexRayLatestValueReception_1 | 992 | FlexRayController::scheduleDynamic 33.8% |
| FlexRayNormalPassiveRecovery | 742 | FlexRayController::scheduleDynamic 34.5% |
| Iso11898XlBerSweep | 1,295 | CanBus::resolveArbitration 26.9%, CanBitTiming::computeFcrc32 8.2% |
| SumoItsG5Intersection | 834 | SumoNodeManager::createHost 17.6%, loading NED folders 7.4% |

FlexRay clock scheduling remains a useful place to investigate the slowest canvas workload. Preserve [observable slot indications](#idle-flexray-minislots) when comparing alternatives. The CAN and intersection profiles spread the work across several functions. A change to one of them needs a separate paired measurement before claiming a speedup.

## Extended debug clock build

The [debug profiles](#debug-cpu-profiles-after-can-period-reuse) show why clock scheduling matters. A single-channel controller still advances through each observable minislot. The oscillator clock rounds deadlines to ticks and adjusts pending events when drift changes. Keeping those calls preserves the timing model, including its response to scripted oscillator changes.

Extended debug CI uses [target-specific Make rules](../.github/inet-clock.mk) to compile four INET implementations with `-Og` instead of `-O0`. These are `ClockBase`, `OscillatorBase`, `DriftingOscillatorBase` and `OscillatorBasedClock`. They serve all users of those clocks in that job. The rules retain debug symbols and explicitly enable `_GLIBCXX_ASSERTIONS` because optimization disabled the local compiler's default standard library checks. The INET and OMNeT++ assertions remain active. Optimized code can be harder to step through. For debugging individual statements, use the normal local build.

The workflow includes the rule file's hash in the extended debug INET cache key and workload identity. It disables precompiled headers for this mixed build to keep compiler settings consistent within each translation unit. With ccache, INET already disables them by default. Local dry runs showed identical release commands and exactly four changed debug compile commands. Stock CI and RODAS build flags are unchanged.

### Paired simulation times

Starting from `fe4092e`, three fixtures ran concurrently on one local host with OMNeT++ 6.5.0 and extended INET. The two libraries used the same objects except for the four clock implementations. Each row gives the median of three paired simulation times in seconds, alternating which build ran first. Generation, compilation and startup are excluded.

| Fixture | Ordinary debug | Optimized clocks | Reduction |
| --- | ---: | ---: | ---: |
| AutomotiveEventChainCanvasVisualizer_1 | 25.230 | 7.256 | 71.2% |
| FlexRayLatestValueReception_1 | 5.472 | 2.228 | 59.3% |
| FlexRayNormalPassiveRecovery | 3.886 | 1.548 | 60.2% |

Each fixture improved in all three pairs. These are local simulation times. Compiling a fresh framework and running the entire suite have different costs.

Run selections, recorded scalar and statistic values, and vector event numbers, timestamps and values matched. A separate pass with dynamic slot recording enabled matched all 414,348 observations in the 12 populated canvas slot vectors. Event-log comparisons matched all 4,956 event headers for `FlexRayScriptedDrift`, `FlexRayDynamicDualChannel` and `FlexRayStaticDualChannel`. These checks cover the sampled configurations.

### Full extended debug suite

The [same-runner comparison](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51706650192) restored the two cached INET libraries and alternated the order of the builds between pairs. All four passes ran 197 fixtures without skips, matched the 272 verified runs by fixture and hit all 196 native compiler cache entries.

| INET clock build | First pair (s) | Second pair (s) | Mean (s) |
| --- | ---: | ---: | ---: |
| Ordinary debug | 58.44 | 57.70 | 58.07 |
| Optimized clocks | 50.46 | 50.78 | 50.62 |

Mean native wall time fell by 12.8% and CPU time by 12.6% on that runner. Summed worker time for the two event-chain canvas fixtures fell from 28.03 to 8.55 seconds. Worker times overlap, so their difference exceeds the wall time saved.

The [first extended run on main](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51704356644) took 17 min 59 s including a debug INET cache miss. Its native checks took 48.87 seconds in debug and 28.45 seconds in release. The release build was unchanged. These times depend on the runner and exclude framework compilation.

## Hot paths after the clock change

In a local extended debug profile with the four optimized INET clock objects, scheduling clock events still accounted for 47.8% of 887 CPU samples in `AutomotiveEventChainCanvasVisualizer_1`. Of those 887 samples, 307 were in the scheduled-event check under that call. Scheduling accounted for 26.8% of 246 samples in `FlexRayLatestValueReception_1` and 26.4% of 201 in `FlexRayNormalPassiveRecovery`. These inclusive counts come from sampling every 10 ms. They include callees and cannot be added together. The scheduling checks remain enabled.

In `Iso11898XlBerSweep`, CAN arbitration accounted for 29.3% of 704 samples. Its callees included bitstream validation (104 samples), vector indexing (43) and individual signal reads (21). Fault evaluation took 70 samples, including random draws and frame selection. Changing the number or order of draws could change the simulated faults.

The transmitter and bus now copy the encoded bits as a range between a vector and the generated signal array. The simulator still exposes the array to inspectors and individual bit edits. Validation, fault selection and random draws are unchanged.

### Paired CAN simulation times

Each local mode ran a warmup for each library and three timed pairs with alternating order. The table gives median simulation seconds across the default runs of each fixture. Debug and release ran concurrently and machine load varied. Both fixtures improved in every pair.

| Fixture | Mode | Runs | Indexed | Bulk | Reduction |
| --- | --- | ---: | ---: | ---: | ---: |
| Iso11898XlBerSweep | Debug | 4 | 5.912 | 4.326 | 26.8% |
| Iso11898XlBerSweep | Release | 4 | 1.312 | 0.885 | 32.5% |
| Iso11898FaultInjection | Debug | 2 | 4.959 | 4.398 | 11.3% |
| Iso11898FaultInjection | Release | 2 | 0.811 | 0.642 | 20.8% |

Run selections, verdicts, sorted scalar and statistic records and recorded vector event numbers, times and values matched, including warmups. A separate local check exercised empty arrays, one bit, 18,167 bits, resizing, duplication and independent edits. These checks cover the sampled configurations and array operations.
