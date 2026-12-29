# How the car maintains a hazard

All four main policies use the [Phase 6](../intersection/) arrival-time
test to start an intervention. The car first needs an observed pedestrian
or cyclist on a conflicting path. A longer hold cannot help if the first
warning arrives after the last opportunity to stop.

The default `policyMode` is `legacy`. The additional modes require continuous
evaluation. They associate an existing hazard with the same observation
keys or with an unambiguous new reporter of the same object class within
the position and velocity bounds. When several candidate tracks meet the
bounds, the controller declines to transfer the identity by proximity.

## Two clocks govern withdrawal

An observation remains usable through `maxAge`, normally 500 ms after
measurement. The controller may retain the hazard for another `holdTime`
(default 2 s). The deadline remains tied to the last accepted measurement
even when the controller issues a new command. A new measurement can move
the deadline forward. Once it passes, the controller removes the track even
if the extrapolated position still lies in the lane.

The car can also withdraw earlier when it estimates that the road user has
passed the lane centre by 1.5 m in the direction of travel. That condition
must persist for `clearTime` (200 ms), which prevents a single sample
near the boundary from immediately ending the intervention.

* **Fixed hold** (`fixed`) suppresses early clearance while evidence is
  missing. Normal clearance applies again when observations resume.
* **Predictive hold** (`predictive`) continues to test the projected
  position using the last reported velocity.
* **Unfiltered occupancy control** (`occupancy`) also projects the position
  but subtracts three position standard deviations from the distance
  travelled beyond the lane centre. The experiment includes this extra
  control in `Prediction` to separate projection from filtering.
* **Kalman hold** (`kalman`) uses the same conservative clearance bound
  after filtering successive positions. It rejects a measurement when
  its two-dimensional residual exceeds `gateSigma` times the standard
  deviation of a single innovation component. Rejection leaves the
  previous evidence time unchanged. The gate cannot establish which
  reporter is correct.

The clearance rule is specific to pedestrians and cyclists crossing a
horizontal lane. A road user with no northward or southward velocity
component cannot clear it by projection alone.

## How uncertainty grows

Before association, the receiver projects each observation to the decision
time using its reported velocity. The filter starts at conflict detection,
with position variance 0.25 m² at unit reliability and velocity variance
1 (m/s)². The initial position–velocity covariance is zero. For each axis
the controller propagates position and velocity together. Over an interval
`t` in seconds the position variance becomes

```text
Pxx(t) = Pxx(0) + 2 t Pxv(0) + t² Pvv(0) + q t³ / 3
```

Here `q` is the square of `processNoise`, a continuous white acceleration
intensity in m²/s³. In `Prediction`, the first retained estimate occurs at
3.04 s. With no further updates, the position variance one second later
is 0.25 + 1 + 0.25/3, or 1.333 m². This example starts at the decision
time. The covariance model omits uncertainty accumulated during projection
from measurement to the first decision.

The assumed measurement variance is `measurementSigma` squared divided by
the mean relative precision of the associated observations. The two
weights, `localReliability` and `remoteReliability`, lie in (0, 1] and
default to one. The remote weight applies to all remote stations. The
unfiltered modes reset the position variance on each fresh measurement.
The model treats the axes independently and omits correlated errors between
reporters. The weights and thresholds are experimental choices. Neither
the radial gate nor the clearance multiplier gives a calibrated collision
probability.

## Read the replay

`policyState` is zero when no hazard is retained, one when at least one
retained hazard has usable evidence and two when all retained hazards are
degraded. A mixed scene can therefore show state one while a particular
track is degraded. At each evaluation, the `predictedX`, `predictedY` and
`predictedSigma` vectors contain one entry per retained track in the same
order. Sigma is the common per-axis position standard deviation in metres.
The separate `risk` signal requests and renews braking. The packet and
actuator events show whether the command arrived and took effect.
