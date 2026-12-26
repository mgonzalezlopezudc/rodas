# Salzburg media

The figures use run 0 of the release build with OMNeT++ 6.5.0, extended
INET and SUMO 1.25.0. Use the same RODAS environment as the showcase.
Start all commands in `showcases/wireless/itsg5/salzburg`.

## Regenerate the data plots

Use the OMNeT++ Python environment with `omnetpp.scave` available.
Keep the three complete runs in a fresh directory. Record the short
event interval on the onboard run to inspect slot timing.

```bash
work=$(mktemp -d)
for config in Direct Delayed; do
    rodas --release -u Cmdenv -c "$config" -r 0 --result-dir="$work"
done
rodas --release -u Cmdenv -c Onboard -r 0 --result-dir="$work" \
    --record-eventlog=true --eventlog-file="$work/onboard.elog" \
    --eventlog-options=message,module \
    --eventlog-recording-intervals=0.89995..0.9022
python3 doc/plot.py "$work/Direct-#0.vec" "$work/Onboard-#0.vec" "$work/Delayed-#0.vec"
```

- `salzburg-vam.svg` uses submission times and the 2.95 s clearance
  samples in `doc/replay.html`. Run `python3 check.py --update` before
  plotting if the configurations have changed.
- `salzburg-recording.svg` uses the speed estimates and occupancy times
  in `event.json`. Speeds in m/s are multiplied by 3.6. Lines connect
  the original observations at their recorded times.
- `salzburg-steps.svg` uses `hazardReactionTriggered` for Direct and
  `brakeApplied` for the two actuator requests. The square marks the
  first `turningSpeed` sample strictly after the request. The diamond
  marks the first sample below the initial speed.
- `salzburg-warning.svg` is a proportional diagram of the Onboard event
  sequence. Subtract the detection time of 0.900 s from the event times
  below. Segment lengths use 400 SVG units per millisecond.

| Simulation time (s) | Observation |
| --- | --- |
| 0.900000000 | The roadside DENM service submits the warning. |
| 0.900248021946489 | The car accepts the DENM and sends CAN frame 0x100. |
| 0.900466021946489 | The gateway hands the payload to the FlexRay controller. |
| 0.902115050 | The gateway's channel A physical layer begins sending. |
| 0.902146075 | The receiving controller delivers the payload to the actuator. |

In the event log follow the DENM from the roadside service to the car.
The car creates a new packet named `can-0x100-0`. Follow its payload to
`canGatewayFlexRay` at the gateway. Find the gateway's `flexRayFrame` on
channel A, then follow the copies through the taps to `peer[1]`. The
controller delivers `flexRayPayload` to the host at the static slot
boundary. The final 31 µs include delivery at that boundary.

## Qtenv captures

Use Run Until in Express mode. The crops show Qtenv's canvas and counter
panel. Use 1.30× zoom for the road and 1.00× for the onboard network.
The car and rider icons in Qtenv mark their SUMO front positions. Their
screen sizes are independent of their dimensions in the traffic model.

| Capture | Configuration | Run until (s) |
| --- | --- | --- |
| qtenv-issued | Onboard | 0.90010 |
| qtenv-received and qtenv-salzburg | Onboard | 0.90030 |
| qtenv-gateway | Outage, open onboard | 0.90030 |
| qtenv-onboard | Onboard | 2.96 |
| qtenv-outage | Outage | 2.96 |
| qtenv-radio-loss | RadioLoss | 2.96 |
| qtenv-d2d | D2D | 0.96 |
| qtenv-cooperative | Cooperative | 0.96 |

Capture the outgoing Onboard frames as described in the Wireshark section
of the showcase. The included file contains two GeoNetworking beacons
and one DENM between them. The rider capture uses the D2D command in
the rider report section. It contains 69 VAMs on BTP-B port 2018.

## Videos

The three silent MP4s use the replay's schematic paths and the embedded
run-0 traces. They run at 25 frames per second with captions in the
picture. The event lists and speed values follow the displayed clocks.
Playback slows or pauses at the following landmarks.

- `salzburg-encounter.mp4` aligns the recording with Unwarned by subtracting
  0.050 s from the simulation time. It holds at 2.900 s elapsed and slows
  the interval from 4.899 s to 5.298 s to show the measured gap.
- `salzburg-rider.mp4` synchronizes D2D and D2D500 from 0.050 to 2.950 s.
  Orange links follow the report submission and reception times. Slow
  motion shows the two radio deliveries at 0.950 and 1.250 s and the
  subsequent requests to stop. The link curvature separates the
  indicator from the vehicle icons.
- `salzburg-warning.mp4` follows Onboard from 0.050 s to 2.950 s of simulation
  time. The activity bars show progress between successive timestamps.
  The radio marker illustrates the delivery interval, including frame
  reception. Its travel speed does not represent propagation speed.

## Data credit

The excerpt, diagrams and videos adapt event 3236809, scenario 3B, from
M. Steinmaßl, K. Rehrl and T. Vornberger, [SIT-PET v1.1](https://doi.org/10.5281/zenodo.19231310)
under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The [data paper](https://doi.org/10.3390/data11040068) describes the
underlying measurements.
