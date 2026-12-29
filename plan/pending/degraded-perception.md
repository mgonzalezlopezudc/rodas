# Phase 7 · Braking through gaps in perception

The [Phase 6 experiment](resilient-urban-intersection.md) observed an early
warning that disappeared before the actuator could respond. Phase 7 asks
how long the car should keep acting when evidence expires. Retain the
legacy controller as the default and compare all policies on the same
remote detections. Score each approach once, even if the car renews a
command many times.

| Stage | Experiment and evidence |
| --- | --- |
| 7.1 Maintain the intervention | [Gap and Prediction](../../examples/automotive/resilience/README.md) separate withdrawal on expiry, fixed retention, predictive release and uncertainty-aware release. |
| 7.2 Track uncertainty | [Policy model](../../examples/automotive/resilience/policy.md) specifies association, covariance, measurement weights, gating and clearance hysteresis. |
| 7.3 Constrain braking | [Road inputs](../../examples/automotive/resilience/road.md) define the delay, finite ramp, friction and actuator saturation controls. |
| 7.4 Schedule communication | [Scenarios](../../examples/automotive/resilience/omnetpp.ini) compare waiting-job priority, adaptive CPM refresh, contention and a periodic sidelink control. |
| 7.5 Increase road complexity | Two simultaneous walkers, turning traffic, cyclists and a moving obstruction share the signalized scene. |
| 7.6 Measure paired outcomes | The [study](../../tests/reports/black-box/18/README.md) records the denominators, comparisons and limitations of twelve paired seeds per route. |
| 7.7 Inspect individual runs | The [replay](../../showcases/automotive/resilience/index.html) links each row to two synchronized policy views and recorded packets. |

The extended release workflow measures the 16 core cases. Scheduled runs
also produce the full paired study. A CPU-time increase over 25% against
the previous matching reference triggers a warning. This is a monitoring
threshold chosen for the project. Differences in hosted runners can
change the result. Keep the latest campaigns available and archive older
idle results explicitly after a replacement succeeds.

The next decision concerns the second walker. Compare predicted occupancy
of the full lane with the current centre-arrival threshold on unseen
geometries. Include clear routes that nearly coincide at the lane centre
and noisy approaches where the first usable observation arrives too late.
Keep the adverse result and its post hoc sensitivity control separate.
