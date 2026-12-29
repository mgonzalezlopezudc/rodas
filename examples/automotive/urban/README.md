# An interconnected urban corridor

This example places the cooperative braking chain from the [resilience
scenario](../resilience/) in a three-junction SUMO street network. The
equipped `car` travels east, while an equipped `observer` approaches from
the opposite direction. Two roadside stations have overlapping sensing
ranges; the second has a 2 m northward position-fix bias, so their reports
can disagree. The car uses the Kalman retention policy by default. Its
perception requests travel through the inherited CAN, Ethernet and actuator
chain; the observer is a reporting station, not a second controlled car.

A pedestrian crosses the first approach, a cyclist turns into the corridor,
and ordinary vehicles turn at junctions. A delivery vehicle stops on the
same road as the car until 22 s, affecting both car following and the
occlusion model. The SUMO vehicle routes share connected junctions and
lanes. The pedestrian's independent path crosses the road geometrically;
SUMO's non-interacting pedestrian model does not itself enforce
pedestrian-vehicle right of way. The crossing controller remains specialized
to the first crossing at x = 55 m, rather than controlling every junction.

`UrbanQuiet` uses the named road users. `UrbanBusy` adds four flows in
opposing and turning directions, as well as twelve fixed background radio
stations that send CAMs and a short DENM burst. These stations model extra
wireless demand and are not tied to the SUMO flow vehicles. The traffic and
radio settings change together, so this pair is a demonstration of a busier
scene, not an isolated measurement of either effect. The biased fix is an
illustrative error, not a calibrated positioning model.

With the [extended framework](../../../README.md#extended-framework) and
RODAS environment active, run from this directory:

```bash
mkdir -p ../../../out/urban-quiet ../../../out/urban-busy
rodas --release -u Cmdenv -c UrbanQuiet --result-dir=../../../out/urban-quiet
rodas --release -u Cmdenv -c UrbanBusy --result-dir=../../../out/urban-busy
```

The 30 s runs record perception vectors and the inherited braking-chain
captures in their result directories. In the checked quiet run, the car
accepted observations from both roadside station IDs 100 and 103 and the
moving observer 101. This demonstrates delivery in that run; it does not
establish detection, collision avoidance, or correct association in every
geometry. The network was generated with SUMO netconvert from
`streets.nod.xml` and `streets.edg.xml` using `--no-turnarounds true`.
