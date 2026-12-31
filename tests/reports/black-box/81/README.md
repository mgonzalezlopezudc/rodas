# Review 81 · FlexRay rate correction at both limits

With eight sync IDs on channel A, the [receiver](../../../protocol/flexray/FlexRaySyncRateMidpoint.test)
stayed active for requests of ±120 and ±121 microticks. Requests of ±122
produced ±121 and EXCEEDS_BOUNDS. With halting disabled the controller
entered NORMAL_PASSIVE and applied the bounded rate to cycle 2.
[Review 75](../75/README.md) records the earlier two positive cases.

## How to distinguish clipping from a constant output

The [FlexRay Protocol 3.0.1 source record](../../../../doc/project/evidence/standard/flexray/protocol-3.0.1/sources.csv)
identifies the edition. For eight values, §§8.6.1–8.6.3 discard the two
highest and two lowest before taking the midpoint of the remaining endpoints.
For rate, the inputs are changes between matching slot IDs. At the negative
limit those endpoints are −147 and −100. Truncating −123.5 toward zero and
applying two ticks of damping yields −121 from an initial rate of zero.
The four retained magnitudes are 100, 102, 128 and 147. Their arithmetic
mean truncates to 119, so even omitting damping cannot make that alternative
match the expected 121. Moving all odd arrivals one tick earlier requests −122. Moving them one
tick later requests −120, which exposes a controller stuck at the limit.

| Requested rate | Even offset | Odd offset | Applied rate | Cycle 2 length in local ticks | State after correction |
| ---: | ---: | ---: | ---: | ---: | --- |
| +120 | +18 | +122 | +120 | 200120 | Active |
| +121 | +18 | +123 | +121 | 200121 | Active |
| +122 | +18 | +124 | +121 | 200121 | Passive |
| −120 | +65 | −46 | −120 | 199880 | Active |
| −121 | +65 | −47 | −121 | 199879 | Active |
| −122 | +65 | −48 | −121 | 199879 | Passive |

The test checks all sixteen deviations by cycle, channel and ID before
checking terms, status and state (§§8.6.4 and 2.3.7.1.4.2). Cycle 2 starts
at local tick 400400 plus the odd offset. The four start times must agree
within 2 fs with the tick indices converted at 25 ns / 1.0001 (§8.7).
The receiver has constant +100 ppm drift and starts synchronized. This
checks the configured limit, leaving its derivation, individual macrotick
placement and sustained recovery outside the observation.

## Reproduction

Run the [recorded commands](executions.csv) with the [recorded inputs](dependencies.csv)
and the extended INET build. Both release and debug verified all six runs.
