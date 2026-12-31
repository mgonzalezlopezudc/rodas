# Review 85 · FlexRay macrotick placement through channel loss

A receiver running at either +100 or −100 ppm kept its prior rate through
a cycle pair in which the only usable channel changed from A to B. It
still applied the odd-cycle offset in the last ten macroticks. When a
same-channel pair became available again, it applied a different rate
starting at the next even cycle.
[Fixture](../../../protocol/flexray/FlexRayMacroticksAcrossChannelLoss.test) ·
[Review 71](../71/README.md) · [Review 80](../80/README.md)

## Channel loss and correction

A nominal transmitter sends sync ID 1 on both channels at 4 µs into
each 5 ms cycle. The test verifies every transmission and every receiver
wire arrival through cycle 9. The scenario disables B at 19 ms, switches
the outage to A at 24 ms and restores A at 34 ms. At restoration, B's
propagation delay increases by 200 ns, equivalent to eight nominal
microticks. This makes the first rate calculated after restoration
distinct from the retained rate.

The paths initially delay the frame by 135 ns on A and 260 ns on B.
The receiver compensates by five and ten microticks, respectively.
The remaining 10 ns puts the reference edge inside the model's
half-microtick sampling interval for both oscillator rates. Each deviation
is predicted from the nominal action point, the propagation delay, the
position of the second BSS bit, the sampling grid and the configured
decoding and delay compensation. The test compares the predicted and
reported deviations by cycle, channel and sync ID before evaluating the
reported correction terms.
[FlexRay Protocol 3.0.1 §§3.2.4, 3.2.6, 8.6.1–8.6.3](../../../../doc/project/evidence/standard/flexray/protocol-3.0.1/sources.csv)

Section 8.6.2 selects the smaller deviation for this single ID when
both channels supply measurements. Section 8.6.3 takes differences of
same-channel deviations between the even and odd cycles. The fixture
requires a valid offset in every completed cycle and a rate term and
status in each completed odd cycle.

| Cycle | Available channel | Offset, fast / slow (µT) | Odd-cycle rate result, fast / slow (µT) |
| ---: | :--- | ---: | :--- |
| 3 | A and B | +21 / −22 | +18 / −18, valid |
| 4 | A | +2 / −2 | |
| 5 | B | +4 / −4 | +18 / −18, missing |
| 6 | B | +2 / −2 | |
| 7 | A and B | +4 / −4 | +26 / −10, valid |
| 8 | A and B | +2 / −2 | |
| 9 | A and B | −4 / −12 | +18 / −18, valid |

In cycle 5 there is no same-channel pair, so the rate computed in
cycle 3 remains in force. In cycle 7 the B deviation changes by
+10 µT for the faster receiver and by +6 µT for the slower one.
Adding the prior rates and damping by two ticks toward zero gives
+26 and −10 µT, respectively. A is present in cycle 7 and contributes
to offset, while B supplies the only rate pair. Both channels supply
a complete pair in cycles 8 and 9. With the passive threshold set to
two consecutive missing odd-cycle results, the test requires the receiver
to remain NORMAL_ACTIVE throughout. [Protocol §2.3.7.1.4.2](../../../../doc/project/evidence/standard/flexray/protocol-3.0.1/sources.csv)

## Macrotick placement

Figure 8-25 allocates each period's microticks across its macroticks.
The fixture predicts transition times at macroticks 2500, 4990 and
4995 in every completed cycle. At each transition it requires the
previous macrotick 2 fs before the prediction and the new macrotick
2 fs after it. It also checks all eleven cycle starts against the
predicted oscillator times within 2 fs. The three probes distinguish
the rate-corrected grid in the first part of the cycle, the start of
offset correction and the corrected spacing in the last ten
macroticks. [Protocol §8.7 and Figure 8-25](../../../../doc/project/evidence/standard/flexray/protocol-3.0.1/sources.csv)

For example, the faster receiver starts cycle 5 at oscillator tick
1,000,495. The retained +18 µT rate puts macrotick 4990 at local
tick 199,618 within the cycle. This leaves 400 microticks in the
cycle budget, and the +4 µT offset makes the final period 404
microticks long. Macrotick 4995 falls on its 202nd microtick, at
oscillator tick 1,200,315 or approximately 30.004874513 ms.
With a zero offset the same macrotick would arrive about 50 ns earlier,
which the two probes distinguish.

The test covers a single sync ID, two constant oscillator rates and
one missing pair from an injected synchronized epoch. It observes
macrotick queries and cycle-start scheduling.

## Reproduction

Release and debug each passed both verified runs. The fixture SHA-256 is
`41e0eafd9c9829897fe132d12d490a0385105999e907d0edd7ad7cc13489fac6`.
The FlexRay sources match RODAS
`fb196ca329ce2541b84bc3214c736e5292dc7395`. The environment uses
OMNeT++ 6.5.0 and INET `413f502e0db5d3bb6f1e8c37e8776fc2a9fea551`
extended to tree `39544ff9c850f9cfde76c44488a152466a370540`.
Select the extended INET build and run both modes.

```bash
set -e
mkdir -p out
export TMPDIR="$PWD/out"
source setenv
export OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials'
for mode in release debug; do
    MODE="$mode" tests/run-test tests/protocol/flexray/FlexRayMacroticksAcrossChannelLoss.test
done
```

The [execution ledger](executions.csv) records both commands and the [input manifest](dependencies.csv) identifies the tested sources.
