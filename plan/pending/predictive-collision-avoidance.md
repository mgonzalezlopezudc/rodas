# Cooperative driving after a perception gap

[Phase 7](degraded-perception.md) left a second pedestrian undetected.
Phases 8–11 follow that encounter from prediction to actuation. The
[study](../../examples/automotive/prediction/) and [review](../../tests/reports/black-box/19/)
record the implemented comparisons. All additions are opt-in.

| Phase | Implemented comparison | Decision still open |
| --- | --- | --- |
| 8 · Predict the encounter | [Footprint overlap](../../examples/automotive/prediction/) with uncertain observations, braking limits, angled crossings, paired seeds and a [synchronized replay](../../showcases/automotive/prediction/index.html) | Compare predicted trajectories under braking and continuing at speed before intervening late. Retain the adverse NearMiss seed 17 result. |
| 9 · Schedule information | Periodic, motion-based, channel-aware, conflict and deadline refresh over ITS-G5 | Replace the sender's idealized ego state with received reports. Measure state age and radio cost independently. |
| 10 · Increase traffic complexity | [Three connected junctions](../../examples/automotive/urban/) with overlapping reporters and mixed road users | Vary road demand and radio load separately, then add a second controlled vehicle. |
| 11 · Disrupt the command path | [Eleven vehicle-network configurations](../../examples/automotive/brakefaults/) including a second gateway path | Introduce common failures at the shared buses and repeat over independent traffic and fault timings. |

The most urgent follow-up is the late-intervention comparison. On a
clear route, slowing down can leave the rear of the car in the crossing
when the pedestrian arrives. Preserve the existing controllers and
compare the nearest corner distance, time in the crossing, contact
speed and extra braking on new routes. Freeze the proposed decision rule
before collecting the next paired sample.
