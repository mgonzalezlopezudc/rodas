# CAN occupancy and FlexRay dynamic scheduling

Even with stuffing estimation disabled, a 64-byte CAN FD payload can put 64
extra bits on the wire. The bus still needs the exact count to measure how
long the fast data phase occupies the channel.

The [CPU profiles](compiler-performance.md) showed frequent calls to the CAN
bus occupancy code and the FlexRay minislot clock. The bus can reuse a count
the transmitter already knows. Two idle FlexRay channels can share a timer
until their schedules diverge.

## What changes

The CAN PHY stores the exact fast-rate bit count on the arbitration bid before injecting faults. The bus reads this count even after discarding the wire bits. It still limits fast-rate occupancy to the elapsed data phase on an abort. A custom bid with no count defaults to −1 and triggers the previous reconstruction from the packet. Estimated frame duration and exact occupancy can differ. For example, the FD fixture sends 64 bytes of `0xF8` with stuffing estimation disabled. The encoded data phase still includes 64 dynamic stuff bits, giving 613 bits at 2 Mbit/s or 306.5 µs.

A dual-channel FlexRay controller can use one clock event for both channels if they start the dynamic segment idle and the controller has no dynamic transmit buffers. The controller advances A then B and emits both slot signals. At the first PHY indication it restores B's pending advance at A's clock deadline before either channel can cancel or move its own timer. The channels then run independently for the rest of the segment. The number of internal events and event numbers may change. Single-channel controllers and controllers with dynamic transmit buffers retain independent scheduling.

## Comparison

The [paired experiment](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51640518023) compared `be26417` and `004a47e` with identical fixtures, default seeds and run selections on one extended INET runner per mode. The [script](https://github.com/mgonzalezlopezudc/rodas/blob/ab4c4d3/tests/measure-model) loaded the matching library and generated signal header for each build. It ran four fixtures concurrently, warmed each build once and alternated the order of four timed pairs. Each time is the median of the four sums of simulation-loop seconds for that fixture. Compilation and startup are excluded. The two changes were measured together, so competition for CPU between fixtures can affect individual results.

| Fixture | Debug before → after (s) | Reduction | Release before → after (s) | Reduction |
| --- | ---: | ---: | ---: | ---: |
| Iso11898XlBerSweep | 12.830 → 7.724 | 39.8% | 3.063 → 2.454 | 19.9% |
| Iso11898FaultInjection | 12.086 → 10.371 | 14.2% | 2.562 → 2.272 | 11.3% |
| FlexRayLatestValueReception_1 | 5.784 → 3.508 | 39.4% | 1.051 → 0.677 | 35.6% |
| AutomotiveEventChainCanvasVisualizer_1 | 16.941 → 16.465 | 2.8% | 2.922 → 2.827 | 3.2% |

XL and latest-value reception were faster in all eight pairs each. One release pair for fault injection was slower by 4.3%. The small visualizer difference is inconclusive. These figures describe the four simulation workloads only.

## Behavioral checks

Within each fixture and mode, all ten executions matched on sorted scalar records, run selection and CAN verdicts. The [vector comparison](https://github.com/mgonzalezlopezudc/rodas/blob/ab4c4d3/tests/signatures.py) matched recorded timestamps and values, excluding event numbers. Each mode had 62 nonempty vectors for XL, 770 for fault injection and 43 for latest-value reception. The visualizer disables vector recording. These comparisons cannot establish every ordering between separate signals at the same time.

The [original suite](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51640456313) passed all 197 fixtures and verified 272 runs per mode. The follow-up fixtures check exact FD occupancy under estimated timing, each XL payload length from 1 through 2,048 bytes, and reconstruction for bids with the count removed at both length boundaries. They also check all 219 idle minislot starts per channel and separate advances at 2,994 µs on B and 3,021 µs on A after traffic on A.

In local debug controls, substituting estimated FD bit counts failed the occupancy assertion. Suppressing B's shared advances left one slot start and failed the 219-start check. Both controls were removed before validation.
