# Review 71 · FlexRay rate and offset dynamics

A synchronized receiver applied a rate of −1 microtick, kept it when the
next two cycles had no same-channel pair, and applied +12 microticks
after both pairs returned. Both channel assignments produced the same
corrections and local timing. The fixture checks every cycle start from
the injected epoch through cycle 7 and probes three odd-cycle macrotick
transitions at femtosecond resolution. [Fixture](../../../protocol/flexray/FlexRaySyncRateDynamics.test) · [Review 68](../68/README.md)

## Stimulus and oracle

The receiver starts at 10 µs with no key slot, a 5 ms cycle, nominal
25 ns microticks and zero oscillator drift. The sender injects valid
sync frames for slot 1 at fixed simulation times. Channel delays of
125 ns on A and 250 ns on B are compensated by 5 and 10 microticks
respectively. Run 0 assigns the deviations as shown. Run 1 exchanges
A and B, including which channel is silent in cycles 2 and 3. The test
requires the complete set of identified deviation measurements and
records the reported correction terms and statuses by cycle.

| Cycle | A deviation (µT) | B deviation (µT) | Offset (µT) | Rate result (µT) | Cycle start (ns) |
| ---: | ---: | ---: | ---: | --- | ---: |
| 0 | +10 | −2 | −2 | | 10,000 |
| 1 | −5 | +6 | −5 | −1, valid | 5,010,000 |
| 2 | +4 | silent | +4 | | 10,009,875 |
| 3 | silent | +7 | +7 | −1, missing | 15,009,850 |
| 4 | −12 | +8 | −12 | | 20,010,000 |
| 5 | +22 | +5 | +5 | +12, valid | 25,009,975 |
| 6 | 0 | 0 | 0 | | 30,010,075 |
| 7 | | | | | 35,010,375 |

FlexRay Protocol Specification 3.0.1 §8.6.2 selects the smaller of
the two deviations for a single slot ID when both channels supply
a sample. The rate calculation in §8.6.3 and Figure 8-18 first takes
odd-minus-even differences separately. For cycles 0 and 1, −15 and
+8 average to −3 after truncating toward zero. Adding 2 microticks of
damping gives −1. Truncating each cycle’s channel mean before subtracting would instead give 0 − 4 and a damped result of −2. Cycles 2 and 3 supply no admissible rate pair.
For cycles 4 and 5, +34 and −3 average to +15. The retained −1 and
2 microticks of damping give +12. The configured rate limit is
121 microticks, so both new terms are within bounds. [Edition and fingerprint](../../../../doc/project/evidence/standard/flexray/protocol-3.0.1/sources.csv)

The cycle duration follows §8.7. Each 5 ms cycle adds the previously
applied rate in microticks, and an odd cycle also adds its current offset.
For example, cycle 3 adds −1 + 7 microticks. The newly calculated rate
first affects the following even cycle. Cycles 2 and 4 each last
4,999,975 ns, showing that the retained rate still affects timing after
the missing pair. Cycle 6 lasts 5,000,300 ns.

Figure 8-25 allocates the remaining microticks over the last ten
macroticks from macrotick 4990. Cycle 1 has 395 microticks in this
period, so macrotick 4995 falls on its 198th microtick. With the cycle
starting at 5,010,000 ns, this places the transition at 10,004,950 ns.
The same calculation gives 20,004,925 ns in cycle 3 and 30,005,025 ns
in cycle 5. At each predicted time the fixture requires macrotick 4995,
with 4994 one femtosecond earlier.

This experiment covers one receiver, one slot ID and one missing pair
between two valid pairs. It starts at the injected epoch and keeps the
oscillator fixed. Multi-ID midpoint selection, limit crossings and
scripted oscillator drift are outside its scope.

## Reproduction

The [ledger](executions.csv) and [input hashes](dependencies.csv) extend Review 68 with [three claims](survey.csv) for clock correction (F070). The native runner verified both runs in release and both runs in debug.
The [fixture](../../../protocol/flexray/FlexRaySyncRateDynamics.test)
has SHA-256 `b4492e2d78ec8326c5d5b087e485f51b52fc680640c45f61a3aa6a01de2d5de0`.
The test targets RODAS `806533e7359c28cb56363e287e03124889fa7245`
with OMNeT++ 6.5.0 and INET `413f502e0db5d3bb6f1e8c37e8776fc2a9fea551`
extended to tree `39544ff9c850f9cfde76c44488a152466a370540`.
Select the extended INET build, then activate the environment and run
the fixture for both modes.

```bash
set -e
mkdir -p out
export TMPDIR="$PWD/out"
source setenv
export OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials'
for mode in release debug; do
    MODE="$mode" tests/run-test tests/protocol/flexray/FlexRaySyncRateDynamics.test
done
```
