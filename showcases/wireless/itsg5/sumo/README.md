# ITS-G5 stations on a SUMO road

One car hears six position reports and accepts no hazard warning. Another
hears only three reports and accepts the warning. Check where each car was
when the roadside unit sent the warning. Its destination covers only part of
the road.

At the [intersection](#signalized-intersection), use the received messages to
identify the right traffic light, advise a driver on speed and give an
emergency vehicle priority.

Use the [extended RODAS build](../../../../README.md#extended-framework).
After sourcing `setenv` in the repository root, run from this directory.
Use `-u Qtenv` to watch the vehicles.

```sh
for c in Profile1 Profile2 Mixed; do
    rodas --release -u Cmdenv -c "$c" -r 0
done
```

SUMO, the road traffic simulator, advances in 100 ms steps. In RODAS,
`SumoNodeManager` creates a station for each equipped vehicle and removes
it when the trip ends. `SumoMobility` updates the station's position.
At 800 ms the roadside station sends a Decentralized Environmental
Notification Message (DENM) about a hazard within 35 m of the origin.
Cars also broadcast their motion in Cooperative Awareness Messages (CAMs).

| Station | Role | CAMs received | DENMs accepted |
| --- | --- | ---: | ---: |
| `vehicle[0]` | Inside the warning area | 3 | 1 |
| `vehicle[1]` | Outside the warning area | 6 | 0 |
| `vehicle[2]` | Ends its short trip and leaves the simulation | 0 | 0 |

Compare `camReceived:count` and `denmReceived:count` in the scalar results.
GeoNetworking broadcasts CAMs directly to neighbors in one hop. For a DENM
it checks the destination area before delivering the warning to the
application. The six CAMs show that the outside car can hear other
stations. A DENM count of zero alone cannot diagnose radio loss.

The counts were identical in all three 4 s runs with OMNeT++ seed set 0
and SUMO seed 42. `Profile1` uses legacy 10 MHz OFDM, `Profile2` uses
next-generation vehicular (NGV) frames, and `Mixed` pairs a legacy
roadside station with NGV-capable cars using a compatible frame format.

The base configurations place vehicle antennas at SUMO's front-bumper centre. The 3D configurations below use roof antennas. The flat INET scene uses SUMO's raw X east and Y north coordinates. The road coordinates already include the 15 m east and 10 m south offsets. The WGS84 origin is 0° N, 0° E.

## 3D views in Qtenv

Use OMNeT++ with Qtenv and OpenSceneGraph support and the extended build. From the `osg/` directory, launch either scene and select
the 3D view in the network inspector. Append `-3D` to the corresponding
configuration name for the other radio profiles.

Start with `CivicSquare` and press Run to bring the two vehicles into the junction.
`WestApproach` frames the slate saloon and `SouthApproach` frames the pearl estate.
`StreetLevel` looks east along the road behind the saloon.
These views use `dusk.rou.xml`, which starts the cars closer to the stop lines at
3 m/s. The earlier `Dusk` name still selects the same close view in daylight.
Use the original `Intersection-3D` for the standard approach distances.

```sh
rodas --release -u Qtenv -f intersection.ini -c CivicSquare
rodas --release -u Qtenv -f intersection.ini -c WestApproach
rodas --release -u Qtenv -f intersection.ini -c SouthApproach
rodas --release -u Qtenv -f intersection.ini -c StreetLevel
rodas --release -u Qtenv -c Profile1-3D --result-dir=results/road-3d
rodas --release -u Qtenv -f intersection.ini -c Intersection-3D --result-dir=results/intersection-3d
```

In the 3D intersection the signal heads display the latest SUMO sample.
Inspect each vehicle's observation vectors to see the phase and timing bound
delivered over ITS-G5. A received observation reflects the sample at
publication time and becomes unavailable when it expires.

## Radio propagation in the 3D configurations

Both scenes use `SumoPhysicalEnvironment` and `DielectricObstacleLoss`, including
in Cmdenv. The [junction](osg/junction.xml) has two buildings and four trees.
The [avenue](osg/avenue.xml) has two buildings and three trees. The offline
generator writes these INET volumes alongside the meshes.

| Scene element | Radio approximation |
| --- | --- |
| Building and rooftop enclosure | Brick block and concrete cap |
| Tree | Wood trunk and spherical forest canopy |
| Signal posts, heads, gantry, radio housing and feed | Aluminium boxes |
| Ground, road, curbs and paving | Concrete base and raised slabs |
| Active SUMO car | Aluminium lower body and glass cabin |

The radio uses material absorption and surface reflection loss along the
direct path. Only intersected volumes attenuate a link. Clear paths over
the avenue can therefore have the same loss as free space. These materials
and shapes are illustrative, without calibration, diffraction or multipath.
Small details such as glazing, wheels and branches are part of the enclosing
volumes. Paint, shadows and the sky have no independent volume.

Both cars face local +X. The visual offset centres each 4.5 m model 2.25 m
behind the SUMO front bumper. Each SUMO step updates the two radio volumes
per car and drops vehicles that have left. Vehicle antennas sit 2.65 m behind
the bumper at 1.57 m above the road. The roadside antenna is at the bottom
of the gantry feed, 5.08 m above the road. Station positions used by ITS
applications remain unchanged.

To reframe a scene, set `*.roadOsgVisualizer.homeView` to the eye coordinates
followed by the target coordinates in metres, with Z up. An empty string
restores automatic framing. Setting `*.roadOsgVisualizer.sceneryModel = ""`
hides the scenery while retaining its radio effects. To run a control with
the same antennas and no obstacle loss, override
`*.radioMedium.obstacleLoss.typename = ""`.

Regenerate both outputs together from the repository root with OpenSceneGraph
development headers installed.

```sh
out=$(mktemp -d)
c++ -std=c++17 images/3d/automotive/generate.cc -losg -losgDB -o "$out/generate"
(cd "$out" && ./generate)
cp "$out"/*.osgb images/3d/automotive/
cp "$out"/*.xml showcases/wireless/itsg5/sumo/osg/
```

## Road network

Generate the road network from the checked-in definitions with SUMO 1.25.0.

```sh
netconvert --node-files road.nod.xml --edge-files road.edg.xml \
  --offset.disable-normalization true --offset.x 15 --offset.y -10 \
  --write-metadata false --output-file road.net.xml
```

## Signalized intersection

A car approaching a junction may see several lights. Which one governs
its path? Run the 5 s scenario with legacy 10 MHz OFDM, NGV or a mix.
Each run spans one complete signal cycle and crosses a UTC hour boundary.

```sh
for c in Intersection IntersectionProfile2 IntersectionMixed; do
    rodas --release -u Cmdenv -f intersection.ini -c "$c" -r 0
done
```

`SumoIntersectionStateProvider` reads the junction map and the signal
program. The roadside station broadcasts two complementary messages.
`MapemService` sends a map (MAPEM) once per second. It connects a pair of
lanes to a signal group, the set of movements controlled by the same light.
`SpatemService` reports the state and timing of those groups (SPATEM)
after each 100 ms traffic step.

```mermaid
flowchart LR
    W["West entrance · lane 1"] --> G2["Group 2"]
    S["South entrance · lane 2"] --> G1["Group 1"]
    G1 --> E["East exit · lane 3"]
    G2 --> E
    P["SPATEM at 0.3 s"] -. "Green" .-> G1
    P -. "Red" .-> G2
```

Each car's `IntersectionObservationApp` matches the two messages by
intersection and map revision (9 here), then looks up the group for its
lane pair. Inspect `movementPhase` at about 0.3002 s in `Intersection`.
The car from the south (`vehicle[0]`) sees protected green (6). The car
from the west (`vehicle[1]`) sees red (3). At about 1.3002 s the south
approach changes to clearance (8), the yellow interval before conflicting
traffic can proceed.

Compare `movementObservationAge` with `movementTimingBound`. The first
measures how old the observation is. The second gives the earliest time
the phase could change, in absolute simulation seconds. A phase value of
−1 means the observer has no usable information, for example before the
first map arrives or once the signal report is 300 ms old. SUMO drives
both vehicles independently of these observations in this scenario.

The intersection shares node and edge inputs with the native traffic-light showcase. Generate its two-link program from this directory.

```sh
netconvert --node-files ../../../mobility/sumo/trafficlights/roads.nod.xml \
  --edge-files ../../../mobility/sumo/trafficlights/roads.edg.xml \
  --connection-files intersection.con.xml --tllogic-files intersection.tll.xml \
  --offset.disable-normalization true --write-metadata false --output-file intersection.net.xml
```

### Speed advice

Compare `IntersectionNoAdvice`, `IntersectionPerfectAdvice` and
`IntersectionSpeedAdvice` in `intersection.ini`. They use the same routes,
a longer initial red for vehicles arriving from the west, and the same
MAPEM/SPATEM traffic. The first leaves speed control to SUMO. The second
uses the simulator's light state and next switch directly. The third uses
the latest received phase for the mapped movement.

```mermaid
flowchart TD
    map["MAPEM · lane pair and signal group"] --> match
    state["SPATEM · phase and earliest end"] --> match
    match["Match intersection, geometry revision and lane pair"] -->|Radio advice| red
    ideal["Direct SUMO timing"] -->|Ideal advice| red
    approach["SUMO approach · controller, link and distance"] --> red
    red{"Matching approach and fresh red timing?"}
    red -->|Yes| speed["Distance ÷ remaining time"]
    speed --> limit{"Below 6 m/s?"}
    limit -->|Yes| apply["Request speed cap"]
    red -->|No| release["Withdraw any cap"]
    limit -->|No| release
    apply --> control["Shared speed control"]
    release --> control
    control -->|Next traffic step| approach
```

On red, the vehicle divides the remaining distance to the stop line by
the time from the same SUMO sample to the earliest known phase end.
For example, 30 m and 8 s give 3.75 m/s. A result below the configured
6 m/s approach speed enters the vehicle's shared speed control. Green,
missing or stale timing, a changed approach and an elapsed timing bound
withdraw the advice. A `speedAdvice` vector value of −1 marks withdrawal.
SUMO continues to enforce its own car-following and signal constraints.
The advertised bound can precede green because another movement may
still need clearance. This policy cannot guarantee a rolling arrival.

### Emergency priority at two signals

Run `CorridorPriority`, `CorridorFixed` and `CorridorUnmatched` in the same
INI file. The roadside `CamService` receives CAMs from the designated emergency
station 501. `CorridorPriorityApp` checks the reported position, heading and age,
then asks each signal up to 90 m ahead to end its side-road green by
starting the existing 2 s yellow. SUMO checks the expected program and
phase before applying the queued request. The original controller
program then serves the main road. Cross traffic follows the traffic lights.
The fixed control disables the controller. The unmatched control listens
for an absent station, 999, while retaining the same traffic and radios.

```mermaid
sequenceDiagram
    participant E as Emergency vehicle 501
    participant R as Roadside receiver
    participant C as CorridorPriorityApp
    participant S as SUMO manager
    participant L as Signal controllers
    E->>R: CAM over ITS-G5
    R->>C: Received position, heading and time
    C->>C: Check station, age ≤ 300 ms and approach
    loop Each stop line up to 90 m ahead
        opt Side road green in the expected program
            C->>S: Queue switch from phase 0 to phase 1
            S->>L: At next step, apply if phase still matches
            L->>L: Side road yellow for 2 s
            L->>L: Main road green
        end
    end
```

In `CorridorPriority`, one CAM triggered both entries in `priorityRequested`
at about 1.0605 s. `SumoScenarioManager` submitted both requests at 1.1 s.
Both side roads showed yellow from the 1.2 s sample, and the main road
first showed green at 3.2 s. In `CorridorUnmatched`, the controller
recorded zero requests. In `CorridorFixed`, the controller is absent,
so there is no request counter.

This example models one eastbound traversal on a straight road with
60 m between stop lines. The station ID is an experiment setting. The
CAM carries ordinary motion data without a priority request field.
The controller expects the sequence `Gr`, `yr`, `rG`, `ry`. The first
character describes the side road and the second describes the main road.
Here `G` means green with priority, `y` means yellow and `r` means red.
The `priorityRequested` vector records controller indices 0 and 1.
To regenerate the network with SUMO 1.25.0, run

```sh
netconvert --node-files priority.nod.xml --edge-files priority.edg.xml \
  --connection-files priority.con.xml --tllogic-files priority.tll.xml \
  --offset.disable-normalization true --write-metadata false --output-file priority.net.xml
```

### Measured trips and reproduction

The six 15 s configurations show the approaches. To measure complete
trips, run the [comparison script](../../../../tests/misc/sumo/check-intersections.py)
from the repository root with embedded SUMO. It extends the runs to 60 s,
adds two controls that block radio reception and writes all 20 completed
trips to `trips.csv`. The figure compares the six original configurations
(15 trips).

```bash
out=$(mktemp -d)
RODAS_MODE=release python3 tests/misc/sumo/check-intersections.py "$out"
python3 showcases/wireless/itsg5/sumo/plot_intersections.py "$out" \
  --output "$out/intersection-results.png"
```

These results use the extended release build, OMNeT++ 6.5.0 seed set 0
and embedded SUMO 1.25.0 seed 42. Each configuration ran once.

![Measured approach speeds, west vehicle waiting times and the trip times of the emergency vehicle and two crossing cars](intersection-results.png)

**A** shows every 100 ms SUMO speed sample for the west approach through
15 s. The ideal and radio traces coincide. **B** shows that slowing early
shortened the wait at the light while the vehicle still stopped once.
**C** shows how priority shifted delay to both crossing cars. The
[Matplotlib script](plot_intersections.py) reads the three approach logs
and the trip totals from the comparison. The last row applies to each
crossing car separately.

| Vehicle | Control | With intervention | Travel time (s) | Waiting time (s) | Stops |
|---|---|---|---:|---:|---:|
| Vehicle from the west | No advice | Received advice | 31.6 → 31.6 | 3.1 → 0.4 | 1 → 1 |
| Vehicle from the south | No advice | Received advice | 27.0 → 27.0 | 0 → 0 | 0 → 0 |
| Emergency vehicle | Fixed time | Priority | 35.5 → 20.4 | 12.5 → 0 | 1 → 0 |
| Cross traffic | Fixed time | Priority | 20.4 → 35.6 | 0 → 13.5 | 0 → 1 |

With a clear radio path the two timing sources gave the same 88 speed
settings and two withdrawals. The car spent more of its approach moving
slowly and 2.7 s less waiting. It still crossed on the same green. The west vehicle used
19.09 g of modeled fuel without advice and 18.41 g with either timing
source. These numbers depend on the supplied arrivals, light programs and
SUMO's default vehicle emissions model. Under priority the emergency vehicle
saved 15.1 s while the two crossing cars together lost 30.4 s.

The extra runs isolate the effect of reception. In
`IntersectionSpeedAdviceNoDelivery`, the roadside station kept sending
messages but the cars could not receive them. Both trips matched
`IntersectionNoAdvice`. In `CorridorPriorityNoDelivery`, the emergency
vehicle still sent CAMs but the roadside station could not receive them.
All three trips matched `CorridorFixed`, as they did when the controller
listened for the wrong station ID.
