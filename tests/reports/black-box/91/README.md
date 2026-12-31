# Review 91 · FlexRay clock correction through a channel outage

The receiver retains its rate correction during six cycles with no sync
frames and one pair with a different channel available in each cycle. It
keeps its cycle grid running as the oscillator changes from +60 to −60
ppm during the outage. After both channels return and the oscillator
changes to +100 ppm, the controller uses the unequal channel
measurements to update the rate and brings its starts within 300 ns of
the nominal sender by cycle 19.
[Fixture](../../../protocol/flexray/FlexRaySyncThroughChannelOutage.test)

## Stimulus and correction

A nominal reference controller with correction disabled sends sync ID 1
on each channel 6 µs into every 5 ms cycle. The test verifies both
transmissions, the expected propagated arrivals and the presence and
identity of each receiver deviation through cycle 22. The receiver
starts from an injected synchronized epoch. The two missing-channel stages let the fixture
distinguish complete loss of the offset input from loss of the
same-channel pair needed for rate correction.

| Cycles | Available channels | Scenario event |
| --- | --- | --- |
| 0–3 | A and B | Establish a positive rate at +60 ppm. |
| 4–9 | Neither | Change to −60 ppm at 23 ms during cycle 4. |
| 10 | A | Restore A at 49 ms. |
| 11 | B | Switch to B at 54 ms. |
| 12 | A and B | Restore A at 59 ms and change to +100 ppm at 62 ms. |
| 13–22 | A and B | Increase B propagation delay from 260 to 635 ns at 64 ms. |

The offset check takes the smaller of the observed deviations when both
channels are available. It requires the sole deviation when one channel
is available and a zero offset with MISSING_TERM when neither is
available. The rate check requires that results occur only in odd
cycles. The restored dual-channel result uses the signed average of the
same-channel odd-minus-even deviations, adds the prior rate and damps
the result by up to two microticks toward zero. The test requires the
first restored result to differ from both single-channel calculations
and from the held rate. The four consecutive missing double cycles
remain below the configured passive threshold of five. The fixture
requires a single NORMAL_ACTIVE entry with no exit during the
observation.

The receiver held +10 microticks through the four missing pairs.
Cycle 11 still applied its −137-microtick offset. In cycles 12–13,
A changed from −22 to −25 microticks and B changed from −22 to −10.
The average of the changes, −3 and +12, truncates to +4. Adding the
retained +10 and damping by two yields +12 microticks for cycle 14.
Using A alone would yield +5, and using B alone would yield +20.
[FlexRay Protocol 3.0.1 §§2.3.7.1.4.2 and 8.6.2–8.6.4](../../../../doc/project/evidence/standard/flexray/protocol-3.0.1/sources.csv)

## Cycle grid

The fixture integrates the configured oscillator frequency between
successive cycle starts and converts the resulting local duration to
25 ns microticks. The duration must account for 200,000 nominal
microticks plus the rate already in force and, in odd cycles, the
newly calculated offset. It allows one microtick in intervals
containing a scripted frequency transition and 4 fs in the remaining
intervals. The receiver must be at least 2,500 ns behind the sender at
the first restored arrival cycle, while the last five starts must be
within 300 ns of the sender. The last two rate results must fall
between +16 and +22 microticks. These phase and rate bands are
scenario tolerances. The receiver was 2,866.61 ns late at the start of
cycle 10 and 3,416.64 ns late at the start of cycle 11. The odd offset
reduced the lag to 541.47 ns at the start of cycle 12. In the settled
window the maximum absolute phase difference was 115.30 ns and the
last two rate results were +18 microticks.
[FlexRay Protocol 3.0.1 §8.7 and Figure 8-25](../../../../doc/project/evidence/standard/flexray/protocol-3.0.1/sources.csv)

The test uses reported deviations as inputs to the correction
arithmetic and observes the timing of cycle starts. [Review 80](../80/README.md)
covers drift changes with continuous sync reception, and [Review 85](../85/README.md)
checks individual macrotick boundaries at constant drift.

## Reproduction

Release and debug each passed one verified run. The fixture SHA-256 is
`0a853e48833617b4b2fdde99eb6d7c60c3ad67928fc4b040df3e3d75f52069a9`.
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
    MODE="$mode" tests/run-test tests/protocol/flexray/FlexRaySyncThroughChannelOutage.test
done
```

The [execution ledger](executions.csv) records both commands and the [input manifest](dependencies.csv) identifies the tested sources.
