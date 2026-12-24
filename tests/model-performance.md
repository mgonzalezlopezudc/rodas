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
