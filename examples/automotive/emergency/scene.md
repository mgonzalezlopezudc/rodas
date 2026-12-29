# The unbraked crossing

At 5.2 s in the 10 ms scene, the car's front bumper has reached
x = 56.9 m. Its rear is still at x = 52.4 m, so the walker at
(55, 58.68) m lies inside the car's footprint. This is the conflict a
braking intervention must prevent. The same van, car and road remain in
place for both controls, where the walker starts farther south.

The [network](crossing.net.xml) gives the road and footpath independent
edges that intersect geometrically. With no shared junction or signal,
SUMO has no crossing priority rule to make the driver yield. The
`nonInteracting` pedestrian model also keeps the walker on the prescribed
path. This arrangement isolates braking commands from SUMO's traffic
responses. It models neither impact dynamics nor a pedestrian reacting to
an approaching vehicle. Assess overlap from positions and dimensions,
since a SUMO collision notification is unnecessary for these paths to overlap.

## Reading the positions

SUMO coordinates increase eastward and northward, in metres. The
[vehicle routes](vehicles.rou.xml) place the stationary delivery van in
a bay. Its body spans x = 47 to 53 and y = 54.8 to 56.8. The van blocks the
direct view from the car's front bumper centre to the walker early in
the approach. For example, at 3 s on the 10 ms grid, this sight line
passes through x = 53 at y ≈ 55.88. By 4 s the entire line lies north
of the van. These are geometric sight lines, independent of any sensor's
mounting point or detection logic.

For a TraCI sample at SUMO time `t` seconds after a step of size `h`,
the first sample occurs at `t = h`. The unbraked car appears at its
departure position in that sample, while the walker has already moved
for one step. The trajectories through 8 s are therefore

- `car` front bumper centre at `(5 + 10(t − h), 58.4)`, heading east,
  with the body extending 4.5 m back and 0.9 m to either side.
- `van` front bumper centre at `(53, 55.8)`, heading east and stopped
  for 60 s.
- `walker` at `(55, y₀ + 1.4t)`, heading north. Each walk spans 42 m,
  so its 30 s duration fits every grid exactly.

The [observer configuration](observer.sumocfg) adds an independent
[westbound car](observer.rou.xml) on a parallel road. Its front bumper
centre follows `(100 − 8(t − h), 68)`, so it can observe the crossing
from the opposite side without interacting with the eastbound car.

## Unbraked samples through 8 s

The table gives the smallest Euclidean distance from the reported
walker position to the closed car rectangle, measured after every
native step with SUMO 1.25.0 and TraCI. Zero means the point reaches or
enters the footprint. With a 0.3 m disk around
the walker, the remaining clearance is 0.251 m for the near miss and
6.490 m for the clear approach.

| SUMO configuration | Step | Initial y₀ | Minimum point distance |
| --- | ---: | ---: | ---: |
| [Crossing](crossing.sumocfg) | 10 ms | 51.4 m | 0 m |
| [Crossing with observer](observer.sumocfg) | 10 ms | 51.4 m | 0 m |
| [Fine crossing](fine.sumocfg) | 5 ms | 51.4 m | 0 m |
| [Coarse crossing](coarse.sumocfg) | 100 ms | 51.4 m | 0 m |
| [Near miss](near.sumocfg) | 10 ms | 49.3 m | 0.551 m at 5.47 s |
| [Clear](clear.sumocfg) | 10 ms | 43 m | 6.790 m at 5.55 s |

To inspect the baseline in SUMO alone, run
`sumo-gui -c crossing.sumocfg --end 8` from this directory. When
comparing grids, account for the car's insertion step. At a common
SUMO time the unbraked car on the 100 ms grid trails the one on the
10 ms grid by 0.9 m, even without any communication or actuation delay.
