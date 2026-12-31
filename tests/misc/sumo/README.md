# SUMO integration checks

## Test explanations

| Test | What it exercises |
| --- | --- |
| [Road geometry](../../unit/SumoRoadGeometry.md) | SUMO network XML parsing and XY projection |
| [TraCI session](SumoTraCISession.md) | Headless child startup, cleanup, and restart |
| [Embedded session](SumoEmbeddedSession.md) | In-process restart and mutual exclusion with TraCI |
| [Synchronization](SumoSynchronization.md) | Traffic tick ordering and validation before snapshot publication |
| [Mobility](SumoMobility.md) | Antenna pose, motion, and atomic updates across bindings |
| [Dynamic hosts](SumoDynamicHost.md) | Creation and removal of Wi-Fi hosts during an in-flight packet |
| [Pedestrian observation](SumoPedestrianObservation.test) | Optional sampling, stage filtering, trip events, and validation before publication |
| [Pedestrian mobility](SumoPedestrianMobility.test) | Initial and sampled antenna poses, sample gaps, and atomic updates with a vehicle |
| [Dynamic pedestrians](SumoDynamicPedestrian.test) | Host selection, IPv4 setup, radio removal on a gap or arrival, and recreation |
| [Speed control](SumoSpeedControl.md) | Request timing, command ordering, and invalid requests |
| [ITS-G5 vehicles](sumo-its-g5.md) | CAM and DENM delivery with live SUMO vehicles |
| [ITS-G5 intersection](sumo-its-g5-intersection.md) | MAPEM and SPATEM delivery and timing at a live SUMO junction |
| [Brake command](AutomotiveEventChainCanvasVisualizer_1.test) and [isolated actuator](AutomotiveEventChainCanvasVisualizer_2.test) | Match the warning, ECU job, gateway decision and separate actuator and monitor outcomes on the 2D canvas |
| [Traffic-light timing](sumo-traffic-light-timing.md) | Phase changes, configured offsets and state-only snapshots on both backends |
| [Building conversion](test_buildings.md) | Conversion of selected SUMO footprints to INET cuboids |
| [Basic showcase](check-showcase.md) | Standalone SUMO pose comparison and near/far packet outcomes |
| [Follow-up showcases](check-followup-showcases.md) | Sampled radio positions, markers, obstruction, warnings, and signals |

## Running the checks

Use Eclipse SUMO 1.25.0 for the reference run. Ubuntu 26.04 packages it as
`sumo=1.25.0+dfsg1-1build2`. The [SUMO
traffic](../../../doc/src/users-guide/ch-sumo.rst) chapter explains which
optional features and external processes you need.

From the RODAS root, [load the environments and build the libraries](../../../README.md#build-on-linux).
Run the focused checks in the matching mode. The event-chain tests use
embedded SUMO and Cmdenv's fake GUI.

```bash
export MODE=release
tests/run-test tests/unit/SumoRoadGeometry.test
tests/run-test tests/misc/sumo/SumoItsG5{,Intersection}.test
tests/run-test tests/misc/sumo/AutomotiveEventChainCanvasVisualizer_{1,2}.test
python3 -m unittest discover -s tests/misc/sumo -p 'test_buildings.py' -v
python3 tests/misc/sumo/check-intersections.py "$(mktemp -d)"
python3 tests/misc/sumo/check-followup-showcases.py "$(mktemp -d)" --skip-quadtree
```

The Python checks use the `rodas` launcher. Set `RODAS_MODE=debug` for
a debug build. The intersection check uses embedded SUMO by default.
Pass `--backend traci` to run it with TraCI. Two of its eight scenarios
block delivery. Without speed advice the westbound trip must match the
unadvised trip. Without the emergency vehicle’s CAMs the corridor must
match fixed timing.

The follow-up check normally requires identical delivery with and without
the QuadTree neighbor cache. With stock INET the cached run misses the
broadcast at 200 ms. Use `--skip-quadtree` to omit that comparison while
still checking the updated and stale receiver positions, out-of-bounds
diagnostic and subsequent scenarios. Omit the option to reproduce the
[cache limitation](../../../COMPATIBILITY.md).

## Checking the 3D showcases

With the [extended framework](../../../README.md#extended-framework), the focused fixtures inspect the
scene graph in Cmdenv without a Qt window. The trace comparison checks
the 2D and 3D crossing configurations.

```bash
tests/run-test tests/misc/sumo/Sumo{Road,Traffic,TrafficLight}OsgVisualization.test \
    tests/misc/sumo/SumoPhysicalEnvironment.test
python3 tests/misc/sumo/check-followup-showcases.py "$(mktemp -d)" --with-osg
```

## Recording the basic showcase

The network for the live showcase comes from the two authored node and edge
inputs. Generate it with Eclipse SUMO 1.25.0 in
`showcases/mobility/sumo/basic`.

```sh
netconvert --node-files road.nod.xml --edge-files road.edg.xml \
    --offset.disable-normalization true --offset.x 100 --offset.y -50 \
    --write-metadata false --output-file road.net.xml
```

From that directory, generate the standalone vehicle positions and record
the RODAS run. The configuration uses seed set 0 and SUMO seed 42.

```sh
sumo -c cars.sumocfg --seed 42 --end 21 --no-step-log true --fcd-output cars.fcd.xml
rodas -u Cmdenv -c General -r 0 --record-eventlog=true \
    --eventlog-file=basic.elog --cmdenv-express-mode=false '--**.cmdenv-log-level=detail'
python3 "$RODAS_ROOT/tests/misc/sumo/check-showcase.py" cars.fcd.xml basic.elog
```

To compare runs, pass the checker both event logs. It compares traffic and
packet records in order. For a Qtenv comparison, record `General` and
`NoRoadOverlay` with event logging enabled. To compare backends, make a second
recording with `'--*.sumoManager.backend="traci"'` and pass both logs to
the checker.

For a direct comparison, use the extended release build and run the
following command at the RODAS root after sourcing `setenv`.

```bash
TMPDIR="$PWD/out" python3 tests/misc/sumo/check-showcase-backends.py
```

The checker verifies the recorded backend for each run. It checks one MAC
reception in the basic showcase and compares the times and powers of all
59,696 samples in the four coverage runs.

## Visual inspection

In Qtenv, inspect `BackgroundTraffic` at 1 s and after arrival, the
`ViewBuilding` configuration, and the traffic light showcase at 0.5 s,
1.2 s, and 1.8 s.

## Traffic-control tests

| Test | What it exercises |
| --- | --- |
| [Vehicle equipping](SumoVehicleEquipment.test) | Selection by vehicle ID, vehicle type, and seeded equipment rate |
| [Vehicle geometry](SumoVehicleGeometry.test) | Attenuation and recovery of a fixed 5.9 GHz path, configured truck dimensions and passenger-car fallback |
| [Vehicle approach](SumoVehicleApproach.test) | Distinct controlled movements from one lane and the bound vehicle's approach view |
| [Signal timing](SumoTrafficLightTiming.test) | Phase and switch-time snapshots around a signal change |
| [Route control](SumoRouteControl.test) | A detour at an unsignalized fork and arrival and stale-request handling |
| [Lane-area detector](SumoLaneAreaDetector.test) | Vehicle and halting counts for an approach with a red-light queue |
| [Signal control](SumoTrafficLightControl.test) | Detector-triggered clearance and ordered phase requests |
| [Advisory receiver](SumoSignalAdvisory.test) | Packet-driven speed requests and release on expiry, stop, or crash |

Generate the two additional routing fixtures with SUMO 1.25.0.

```sh
cd tests/misc/sumo/fixtures
netconvert -n fork.nod.xml -e fork.edg.xml -o fork.net.xml --write-metadata false
netconvert -n turn.nod.xml -e turn.edg.xml -x turn.con.xml -i turn.tll.xml \
    -o turn.net.xml --write-metadata false
```

The follow-up checker also compares live signal advisory, no-response, and
no-delivery runs for both backends. It checks packet reception, the first
changed speed sample and the release, then reads each run's trip records.
