# Review 95 · FlexRay correction from three sync IDs through loss and recovery

A receiver running with changing oscillator drift enters NORMAL_PASSIVE at
the end of the second consecutive double cycle with missing correction. It
keeps measuring and correcting its clock while passive, resumes slot 4
transmission after a valid double cycle with sufficient recovery credit and
two distinct startup pairs, and halts when a later outage reaches the fatal
threshold. [Fixture](../../../protocol/flexray/FlexRayMultiSyncPassiveRecovery.test)

## Loss, recovery, and transmission

The fixture injects an already synchronized epoch and sends wire frames
for three static sync IDs. It correlates the receiver's wire starts with the
scripted injection times and transmission IDs, then checks the exact set
of reported measurements by cycle, sync ID and channel. The receiver is
an ordinary node with a passive threshold of two missing double cycles,
a fatal threshold of three, and a recovery threshold of two valid double
cycles. The test scripts the presence of frames at the sending PHY and
observes a direct link.

| Cycles | Sync input | Expected effect |
| --- | --- | --- |
| 0–3 | Three startup IDs on both channels | Establish a positive rate correction at +60 ppm. |
| 4–7 | Missing in 4–5, restored in 6–7 | The valid pair clears the first missing pair. |
| 8–11 | No sync frames | Drift steps to −60 ppm at 43 ms. The receiver stays active for the first missing pair and enters passive at the end of cycle 11. |
| 12–13 | Three startup IDs on both channels | Drift steps to +100 ppm at 62 ms. The pair earns one recovery credit, and changed injection delays in cycle 13 distinguish the correction inputs. |
| 14–15 | All three IDs on A in cycle 14 and B in cycle 15 | The offset stays valid, but the absence of a common channel leaves the rate missing and clears recovery credit. |
| 16–17 | Three startup IDs on both channels | A fresh valid pair earns one credit. The receiver remains passive. |
| 18–19 | Three sync IDs on both channels, startup flag only on ID 2 | The rate and offset stay valid. One eligible ID across both channels leaves the ordinary node passive. |
| 20–23 | Startup IDs 2 and 3 in cycles 20–21, all three in 22–23 | The valid pair in 20–21 supplies sufficient startup pairs and restores active transmission in cycle 22. |
| 24–29 | No sync frames | Drift steps to −40 ppm at 123 ms. The receiver becomes passive at the end of cycle 27 and halts at the end of cycle 29. |

The receiver must emit exactly five state changes, including the initial
active entry. It sends exactly one non-null slot 4 frame on channel A in
every expected active cycle, and the wire observer must see no other
receiver frame through 151 ms. The sequence distinguishes premature
entry after a reset, early recovery with one startup identity, and an
extra cycle after the fatal threshold. The two passive entries occurred
at 60.012017 ms and 140.012369 ms. The controller returned to active
at 110.010185 ms and halted at 150.013669 ms. [FlexRay Protocol 3.0.1
§§2.3.7.1.2–2.3.7.1.4 and Figures 2-15–2-18](../../../../doc/project/evidence/standard/flexray/protocol-3.0.1/sources.csv)

## Correction and cycle timing

For offset, the test takes the lesser channel deviation for each sync
ID that was measured on both channels, then takes the median of the
three resulting values. For rate, it subtracts each even deviation
from the following odd deviation for the same ID and channel, averages
each ID's available differences with truncation toward zero, and
takes the median. It adds that median to the prior rate and damps
the result by up to two microticks toward zero. Cycle 13 must produce an
offset different from either single-channel median or the three-ID
mean. Its middle rate input must come from the average of ID 2's two
channels and yield a different result from either channel alone, the
three-ID mean or the held rate. With no same-channel pair, the odd
rate reports MISSING_TERM and retains its prior value. With no sync
measurements, the offset reports MISSING_TERM and returns zero. In
cycle 13 the per-ID offsets were −31, −78 and −59 microticks. The
median of the rate differences +40, +3 and −18 was +3 microticks.
For ID 2, the signed channel differences +13 and −6 averaged to +3
after truncation. Adding the previous +10 and damping by two gave
+11 microticks. Cycle 15 held +11 despite a valid offset of +16.
[FlexRay Protocol 3.0.1 §§8.6.1–8.6.4 and Figures 8-16–8-18](../../../../doc/project/evidence/standard/flexray/protocol-3.0.1/sources.csv)

The test converts every cycle interval, including the last interval
ending at HALT, to 25 ns local microticks using the configured
piecewise oscillator frequency. It expects 200,000 nominal microticks
plus the rate in force and any applicable odd-cycle offset. The
tolerance is one microtick for each interval containing a drift
step and 4 fs in the other intervals. The final valid rate at +100 ppm
must be 16–22 microticks. The arithmetic uses reported deviations, and
the grid check observes cycle boundaries after an injected epoch.
[FlexRay Protocol 3.0.1 §8.7 and Figure 8-25](../../../../doc/project/evidence/standard/flexray/protocol-3.0.1/sources.csv)

## Reproduction

Release and debug each passed one verified run. The fixture SHA-256 is
`18198a006930c760c47d54f5ed2d0923bda46a63bb2bf76e04c2b910fa583aaa`.
The FlexRay sources match RODAS
`76ed6981978a18d130e5eb9da0136c7137797906`. The environment uses
OMNeT++ 6.5.0 (build `261029-ccd51e11a4`) and INET
`413f502e0db5d3bb6f1e8c37e8776fc2a9fea551` extended to tree
`39544ff9c850f9cfde76c44488a152466a370540`. Select the extended INET
build and run both modes.

```bash
set -e
mkdir -p out
export TMPDIR="$PWD/out"
source setenv
export OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials'
for mode in release debug; do
    MODE="$mode" tests/run-test tests/protocol/flexray/FlexRayMultiSyncPassiveRecovery.test
done
```

The [execution ledger](executions.csv) records both commands and the [input manifest](dependencies.csv) identifies the tested sources.
