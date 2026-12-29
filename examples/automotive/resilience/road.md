# Road inputs for the resilience study

The four configurations retain the Phase 6 UrbanJunction traffic-light ID
`centre`, the original car and observer routes, and the crossing at
(55 m, 58.4 m). They use a 20 ms SUMO step. `near.sumocfg` uses the
unchanged Phase 6 network and vehicles, but starts the walker at 49.5 m;
at 5 s the unbraked car reaches x = 54.8 m while the walker is at y = 56.5 m.
This geometry is a near miss, not proof of a collision or of successful braking.

The other configurations add a second pedestrian path at x = 56.5 m,
a moving delivery vehicle `occluder`, an `adjacent` car, and `turner`,
which turns from eastIn onto southOut. They retain the two cyclists
`cyclistSouth` and `cyclistNorth`. The new adjacent road is an independent
SUMO edge: it gives moving objects adjacent to the car but does not model
lane changing or car-following interaction with westIn. The two pedestrian
paths also cross road lanes without SUMO junction interaction, so their
motion is controlled by the study rather than traffic-light priority.

In `complex`, both pedestrians begin at y = 51.4 m and travel at 1.4 m/s;
at 5 s both are on the car's path, 1.5 m apart. `slow` selects 20 km/h,
0.8 m/s walkers and 3 m/s cyclists; `fast` selects 70 km/h, 2.5 m/s
walkers and 10 m/s cyclists. These are commanded initial and maximum speeds,
not guarantees throughout a run: traffic interactions can slow vehicles.
The `Fast` configuration sets the OMNeT++ mobility bound to 20 m/s,
above the 19.4444 m/s initial speed. The walkers depart at the same time
in all three scenes but reach the crossing at different times. This
comparison changes several speeds together. `junction.nod.xml`, `junction.edg.xml`, and
`junction.con.xml` generate `junction.net.xml` with `netconvert` using
`--offset.disable-normalization true --no-turnarounds true --tls.green.time 12`.

The speed cap is only one part of a braking experiment. With `physicalBraking`
enabled, the actuator caps deceleration by both the actuator maximum and
`roadFriction * 9.80665`, and ramps its magnitude at `brakeJerk` m/s³. The
optional actuator delay precedes onset. Its stopping-distance signal is an
analytical estimate at onset from the speed at command acceptance, delay,
initial command and configured limits; it is not the distance measured by
SUMO, and subsequent command changes or other speed controls can change the
outcome. SUMO's own acceleration and traffic rules still apply.
