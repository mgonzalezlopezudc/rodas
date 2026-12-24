# CAN and FlexRay simulation cost

The [CPU profiles](runner-scaling.md) identified frame construction and scheduling as major costs in four simulations. These changes avoid repeated work within one frame or slot.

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
