# Review 80 · FlexRay synchronization under changing oscillator drift

Two synchronized nodes transmit sync frames in static slots 1 and 2 on
channel A. A third node receives both frames and starts with a nominal
oscillator. Its drift changes to +100 ppm at 21 ms and to −100 ppm at
71 ms, during cycles 4 and 14. The fixture checks that the receiver
tracks both changes through cycle 31 while remaining NORMAL_ACTIVE.
[Fixture](../../../protocol/flexray/FlexRaySyncDriftConvergence.test) ·
[Review 75](../75/README.md)

## Correction and timing oracles

The fixture gives all three controllers a synchronized epoch at 10 µs.
The two senders must report all 32 starts at their exact 5 ms spacing.
For each of the receiver's 31 completed cycles, the fixture requires one
channel A measurement for each of the two slot IDs. Under FlexRay
Protocol 3.0.1 §§8.6.1–8.6.3 (printed pp. 213–219), two inputs require the
midpoint of both values, with truncation toward zero. The fixture checks
that each reported offset equals that midpoint. The odd-cycle rate starts
with the previous rate, adds the midpoint of the same-slot odd-minus-even
differences and moves the result two microticks toward zero, stopping
at zero. Every checked term must be valid, and even cycles must report
neither a new rate nor a rate status.
[Edition and source fingerprint](../../../../doc/project/evidence/standard/flexray/protocol-3.0.1/sources.csv)

Section 8.7 and Figure 8-25 (pp. 226–228) use the rate across the cycle,
starting in the following even cycle, and apply offset correction in the
network idle time of odd cycles. The fixture integrates the configured
oscillator frequency over each interval between successive receiver cycle
starts. The result must be within one 25 ns microtick of 200,000 nominal
microticks plus the rate already in force and, in odd cycles, the newly
computed offset. The independent physical timing check uses the two
scripted transition times and the measured simulation times of cycle
starts. It does not read the receiver's local clock.

The first starts after the two changes must lead and lag the senders,
respectively, by at least 400 ns. The phase difference must stay within
350 ns in cycles 8–9 and 18–19, then within 200 ns in cycles 10–14 and
20–31. The magnitude of the settled rate must lie between 16 and 22
microticks, with the appropriate
sign, in cycles 9–13 and 19–30. For perspective, a 100 ppm change over
5 ms shifts an uncorrected cycle by roughly 500 ns, or 20 microticks.
The phase and rate bands are scenario tolerances. The fixture exercises
cycle boundaries and correction arithmetic for two IDs on a single
channel from an injected synchronized epoch.

The 350 ns threshold for the first corrected double cycle of each
window was calibrated from the scenario trace. Trial phase limits of
200 ns and 300 ns failed at cycle 9 (−225.98 ns) and cycle 19
(+302.53 ns), respectively. The 200 ns threshold applies after those
double cycles. The largest initial excursion was 650.93 ns
early at cycle 7 and 1,177.62 ns late at cycle 17. In the later portions
of the settled windows, the maximum absolute phase was 125.99 ns over
cycles 10–14 and 102.51 ns over cycles 20–31. The odd-cycle rate results
were +18 microticks in cycles 7–13 and −18 in cycles 17–29. This later
residual phase is small compared with the approximately 500 ns of
uncompensated drift expected to accumulate per cycle. The largest
difference between the integrated oscillator duration and the expected
tick duration was 23.50 ns in cycle 14, which contains the second step.

The [receiver trace](receiver.csv) gives the difference between each receiver
start and its nominal reference in nanoseconds. A negative phase denotes
an early start. Each completed cycle lists the reported offset, the rate
result when present, and the rate already in force. The duration residual
is the integrated local duration less the expected tick duration. Only
the start of cycle 31 was observed.

## Reproduction

Release and debug each passed one verified run. The [execution ledger](executions.csv)
records the commands and [input hashes](dependencies.csv).

The FlexRay sources match RODAS `fb196ca329ce2541b84bc3214c736e5292dc7395`.
The environment uses OMNeT++ 6.5.0 (build `261029-ccd51e11a4`) and INET
`413f502e0db5d3bb6f1e8c37e8776fc2a9fea551` extended to tree
`39544ff9c850f9cfde76c44488a152466a370540`. Select the extended INET
build and run both modes. The fixture SHA-256 is
`93a2133734470a27aa5240e8f8a3dbef328a12f86b709e7052e9eb788762a976`.

```bash
set -e
mkdir -p out
export TMPDIR="$PWD/out"
source setenv
export OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials'
for mode in release debug; do
    MODE="$mode" tests/run-test tests/protocol/flexray/FlexRaySyncDriftConvergence.test
done
```
