# A pedestrian crossing just before the stop line

The eastbound car has a green light, but a delivery van conceals a
pedestrian approaching the road. At 3 s the car's front bumper centre
is at (34.8, 58.4) m and the walker is at (55, 55.6) m. The line
between them passes through the van, which occupies x = 47 to 53 m
and y = 54.8 to 56.8 m. By 4 s the walker has reached y = 57 m,
so the entire line passes north of the van. These sight lines explain
the potential advantage of an earlier observation from another position.
The actual warning time also depends on the sensor and message processing.

The [junction](junction.net.xml) has four straight movements around
(65, 63.2) m. Eastbound and westbound traffic receive 12 s of green
and 3 s of yellow before the same sequence begins on the cross street.
The [two cyclists and following car](vehicles.rou.xml)
queue at the red light and begin to move when it turns green at 15 s.
Meanwhile, the westbound observer travels
from x = 165 m towards the crossing at 8 m/s along y = 68 m.
The van remains in its bay for 60 s.

The walking path crosses the eastbound lane 2.8 m before its stop line.
It is an independent SUMO edge with the `nonInteracting` pedestrian model,
so the traffic light governs the vehicles at the junction while neither
the driver nor the walker automatically yields at the footpath. This
lets the experiment isolate the effect of an external brake command.
Assess overlap from trajectories because SUMO can move the two bodies
through each other without reporting a collision.

## Reproducing the encounters

Coordinates increase eastward and northward in metres. After the first
20 ms step, the eastbound car appears at x = 5 m and the pedestrian has
already walked for one step. At SUMO time `t` in seconds the unbraked front
bumper centre is at (5 + 10(t − 0.02), 58.4) m. The body extends 4.5 m
behind that point and 0.9 m to either side. Each walker travels north at
1.4 m/s along x = 55 m.

The following distances use the reported pedestrian point and the nearest
point of the closed car rectangle. They were sampled through TraCI every
20 ms for 16 s with SUMO 1.25.0 and seed 42, without brake commands.

| Configuration | Starting y (m) | Reaches lane centre (s) | Minimum distance (m) | First minimum (s) |
| --- | ---: | ---: | ---: | ---: |
| [Crossing](crossing.sumocfg) | 51.40 | 5.0 | 0 | 5.02 |
| [Clear](clear.sumocfg) | 43.00 | 11.0 | 6.776 | 5.56 |
| [Repeat](repeat.sumocfg), first walker | 51.40 | 5.0 | 0 | 5.02 |
| [Repeat](repeat.sumocfg), second walker | 46.36 | 8.6 | 3.448 | 5.52 |

The second encounter depends on the first stop. To see why, run
`repeat.sumocfg` with TraCI and call `traci.vehicle.setSpeed("car", 0)`
after the 3.32 s step, then `traci.vehicle.setSpeed("car", -1)` after
the 6.30 s step to return control to SUMO. In this separate timing
experiment the car stopped at x = 49.011 m, then accelerated at
2.6 m/s² and first overlapped the second walker at 8.44 s. These
command times illustrate the geometry. The coupled simulation determines
its own intervention times.

## Regenerating the network

Run the following command from this directory with SUMO 1.25.0.
The explicit road shapes preserve the divided approaches, and the
connection file limits traffic to the four through movements.

```sh
netconvert -n junction.nod.xml -e junction.edg.xml -x junction.con.xml \
    --offset.disable-normalization --no-turnarounds --tls.green.time 12 \
    -o junction.net.xml
```
