# Review 75 · FlexRay midpoint and rate limit under drift

Two runs give a synchronized TT-D receiver eight sync slot IDs on channel A
with its oscillator fixed at +100 ppm. The first run reaches the inclusive
rate limit of +121 microticks and stays in NORMAL_ACTIVE. The second moves
the odd-cycle frames one receiver microtick later, producing +122 before
limiting. The receiver reports +121 with EXCEEDS_BOUNDS, enters
NORMAL_PASSIVE and uses the clipped rate in the following even cycle.
[Fixture](https://github.com/mgonzalezlopezudc/rodas/blob/fb196ca329ce2541b84bc3214c736e5292dc7395/tests/protocol/flexray/FlexRaySyncRateMidpoint.test) ·
[Review 71](../71/README.md)

## Stimulus and oracle

The receiver starts at an injected epoch with no key slot. Each of the
eight sync IDs arrives in its own static slot in cycles 0 and 1. The fixture
requires exactly sixteen measured deviations with matching cycle, channel
and ID. The table gives the first run in local oscillator microticks. In
the second run, each odd deviation and each difference increases by one.

| Slot ID | Even deviation | Odd deviation | Odd minus even |
| ---: | ---: | ---: | ---: |
| 1 | −70 | 107 | 177 |
| 2 | 18 | 169 | 151 |
| 3 | −9 | 93 | 102 |
| 4 | 75 | 58 | −17 |
| 5 | −34 | −10 | 24 |
| 6 | 55 | 191 | 136 |
| 7 | 7 | 154 | 147 |
| 8 | 45 | 145 | 100 |

Protocol 3.0.1 §8.6.1 and Figure 8-16 (printed pp. 213–214) discard the two
highest and two lowest inputs when there are eight IDs. For §8.6.2
(pp. 214–216), the remaining endpoints are −9 and 45 in cycle 0, and
93 and 154 in cycle 1. Their midpoints give offsets of +18 and +123.
The second run gives the same even offset and an odd offset of +124.
Both odd offsets are inside the configured +153-microtick limit.
[Edition and fingerprint](../../../../doc/project/evidence/standard/flexray/protocol-3.0.1/sources.csv)

For §8.6.3 and Figure 8-18 (pp. 217–219), the receiver first takes the
odd-minus-even difference for each matching slot on channel A. The
first run leaves endpoints of 100 and 147 after discarding outliers.
Their mean truncates to 123, and damping of two gives 121 from the
initial zero rate. The second run leaves 101 and 148, giving 124
before damping and 122 after damping. The +121 microtick bound follows
Appendix B.4.18 Constraint 29 (pp. 306–307) for 200,000 microticks per cycle
and a configured maximum deviation of 300 ppm. Both cases report +121.
Only the second signals EXCEEDS_BOUNDS and enters NORMAL_PASSIVE because
halting is disabled (§§2.3.7.1.4.2 and 8.6.4, pp. 65–66 and 219–220).

For §8.7 (pp. 226–228), cycle 0 lasts 200,000 oscillator ticks, cycle 1 adds
its odd offset, and cycle 2 lasts 200,121 ticks. The expected start indices
are 400, 200400, 400523, and 600644 in the first run. The latter two
increase by one in the second run. Each index is converted independently
with a period of 25 ns / 1.0001 and a 2 fs tolerance for representation
at femtosecond resolution. Deviations, correction terms and statuses
are exact integers. The measurement schedule accounts for wire delay
and the receiver’s reference-strobe sampling. Cycle 2 has no injected
frames and reports a missing offset, while its duration still exposes
the applied rate.

This covers a scripted phase disturbance over one double cycle on one
channel. The sender injects separate slot IDs directly onto the passive
trunk. The fixture starts from a synchronized epoch with constant drift
and observes through cycle 3.

## Reproduction

The FlexRay sources match RODAS `806533e7359c28cb56363e287e03124889fa7245`
with OMNeT++ 6.5.0 and INET `413f502e0db5d3bb6f1e8c37e8776fc2a9fea551`
extended to tree `39544ff9c850f9cfde76c44488a152466a370540`.
The runner verified both runs in release and in debug. The fixture has
SHA-256 `b26490b115f19cb1118655f1fa9d950ca6adadd2f89d7f0dd4c4158f53499672`.
Select the extended INET build and run both modes.

```bash
set -e
mkdir -p out
export TMPDIR="$PWD/out"
source setenv
export OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials'
for mode in release debug; do
    MODE="$mode" tests/run-test tests/protocol/flexray/FlexRaySyncRateMidpoint.test
done
```

The [execution ledger](executions.csv) records both modes with their [input hashes](dependencies.csv).
