# What happens when only one direction works?

The [seed-zero comparison](comparison.csv) recorded no rear warning in
`AdaptiveOneWay`. Just 168 ms before the lead car braked, it heard a cooperative
awareness message from the rear car. The lead station therefore suppressed the
second copy. Its own ITS-G5 transmitter was operating at 1 pW, so the warning
never reached the rear. In the matched `HybridOneWay` run, the cellular copy
arrived after 14 ms and the actuator applied the command after 17.146 ms.
The [interactive replay](../../../../showcases/wireless/cellular/) lets readers
inspect the decision and the missing events side by side.

## Independent review

A fresh reviewer derived the inputs and failure conditions from the
[checker](../../../misc/cellular/check.py), the two-cell, braking and cooperation
configurations and their test inputs before examining claims `cellular-1` through
`cellular-10` in the [register](../../../quality/claims.csv). The review excluded
implementation code, prior verdicts and run output. The [review record](../../../quality/reviews.csv)
identifies the final fingerprint. [File hashes](inputs.sha256) identify the
snapshot based on `9dc9df28`. The [previous report](../20/) retains its original
inputs and covers the earlier four claims.

| Observation | Limit |
| --- | --- |
| The receptions bracketing the cell change have consecutive frame identifiers in both directions. The measured gaps were 82 ms downlink and 101 ms uplink with a 20 ms sending interval. | A loss elsewhere in the trace could still pass. These are receive gaps, which include scheduling and buffering. |
| In Hybrid, both UE payload logs, the original submission and the single acceptance have identical bytes. The rear accepts before cellular arrival. | The logs cover selected runs. They cannot resolve every internal route or establish the absence of duplicates after the run. |
| The nominal and one-way adaptive cases both record a recent CAM and no cellular submission. With both directions suppressed the sender uses NR and the rear accepts at downlink. | A recent observation describes reception from the other car. It cannot certify delivery to it. |
| The two overlapping PC5 transmissions yield no rear acceptance. On separate subchannels they produce two concurrent acceptances and one actuation. The forced-failure run records two negative acknowledgements around a retry. | These are slot-model regressions. The [independent calculations](../../../../integrations/simu5g/sidelink/model.md) cover selected resource and decoding decisions. |
| The crossing requests zero speed at positive risk samples. Both platoon followers issue limits below 15 m/s. Stale and overloaded queues produce distinct outcomes. | The regression observes requests and report timing. A speed request alone cannot establish the resulting vehicle motion. |

The checker observes ordinary braking for 1.7 s, relay overrides for 3 s and
cooperation for 2 s. The [single-warning comparison](../../../../integrations/simu5g/examples/braking/compare.py)
runs the road for 3 s. Nine separate in-memory changes to recorded vectors
were rejected by the reviewed checker. They introduced a frame-number gap,
a different accepted path, a duplicate brake command, an unexpected cellular
submission, a 501 ms peer age, missing overlap, positive feedback in place of
NACK, a nonbinary risk value and a constant 15 m/s rear platoon command.
The unmodified inputs passed the same checks first.

## Reproduce the checks

Prepare the selected INET variant and matching Simu5G library using the
[integration guide](../../../../integrations/simu5g/). From the repository
root, run the checker in the corresponding build mode.

```sh
python3 tests/misc/cellular/check.py --mode debug
python3 tests/misc/cellular/check.py --mode release
python3 integrations/simu5g/examples/braking/compare.py --jobs 3
```

## Longer runs

The [eight cooperative runs](cooperation.csv) include SUMO speed samples beyond
the regression's two-second window. With fresh reports the middle and rear
platoon vehicles reached minima of 12.45 and 13.37 m/s respectively. Both
stayed at 15 m/s without reports or with stale reports. In the crossing the
receiver slowed to 3.21 m/s, compared with 8 m/s without reports. All eight
runs recorded zero collisions. See the [experiment definitions and limits](../../../../integrations/simu5g/examples/braking/cooperation.md)
for how queueing, expiry and SUMO interact.

The [update campaign](updates.csv) and [sustained brake runs](stops.csv)
use the [matched experiment protocol](../../../../integrations/simu5g/examples/braking/study.md).
The 12 seeds gave 120 timely deliveries out of 120 for hybrid service under
one-way suppression, compared with zero for adaptive service. Checks against
the exported vectors confirmed each version's timestamp, delivery latency,
cellular submission count and the time integral of information age. The SUMO
collision files agreed with the recorded counts. These are additional
experiment results outside the ten reviewed regression claims.

## Build and execution evidence

All four local builds used OMNeT++ 6.5.0, Simu5G 1.9.0 at
`524f22705028bb638ad1d5ccb3069b735354a4a8` and the matching prebuilt INET
libraries. The Simu5G and RODAS libraries were built in separate clean trees
for each INET variant. Simu5G compilation used a precompiled common header
with the selected mode's flags. Stock INET used the initialization patch.
The extended build used unmodified Simu5G.

| INET | Debug | Release |
| --- | ---: | ---: |
| Stock 4.8.0 | 26/26 | 26/26 |
| Extended 4.7.0 | 26/26 | 26/26 |

The [checker output](checker.txt) matched across all four runs after sorting
lines to remove parallel completion order. These comparisons cover the
printed values and the checker's assertions. The longer studies used the
extended release environment. The local matrix does not exercise GitHub's
cache service.
