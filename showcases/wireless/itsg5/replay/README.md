# Replay a brake warning

The rear car has received the warning. Its speed is still unchanged. Use the
[connected vehicle replay](#follow-one-warning-through-the-vehicle) to find
the last stage the command reached. The [motorway
replay](#inspect-the-motorway-and-gateway-experiments) follows six vehicles
and includes a separate gateway experiment.

## Follow one warning through the vehicle

Why can the rear car receive a warning in less than a millisecond
and still travel at its original speed 90 ms later? The [vehicle
platform](../../../../examples/automotive/platform/) replay follows
one message through the radio, the car's own networks and the road
traffic simulator (SUMO). Start with **Domain** and compare these
four stages on the replay clock.

| Time | Recorded event | What to look for |
|---|---|---|
| 810 ms | The front car brakes and sends a warning. | Both followers accept the radio message. Only the rear car feeds this command timeline. |
| 811.491 ms | The Ethernet monitor sees a copy. | `BrakeCanApp` sent the command over the Controller Area Network (CAN). After 1 ms of work in `AutomotiveEcu`, `CanGateway` produced two copies. |
| 812.146 ms | `BrakeActuator` receives the FlexRay copy. | The actuator waits for its scheduled slot, then starts requesting lower speeds every 10 ms. |
| 900 and 1,000 ms | SUMO processes nine requests together at 900 ms. | SUMO has already sampled 15 m/s at 900 ms. The next sample shows 14.595 m/s. |

![Interactive vehicle replay with measured positions, a CAN to FlexRay brake command, and rear speed compared with the no-warning control](connected.png)

Use the [platform release build](../../../../examples/automotive/platform/#reproduce-the-experiments)
and Python 3.11 or newer. From this replay directory in the same shell,
record the runs below. Keep the platform's Cmdenv log prefix and module
log levels. For a shorter recording, keep just `Domain` and `NoWarning`.

```sh
out=$(mktemp -d)
(
    cd ../../../../examples/automotive/platform || exit 1
    for config in Domain DomainOutage Distributed Zonal NoWarning DomainCut DomainCutSingle DomainLate ZonalLate
    do
        ../../../bin/rodas --release -u Cmdenv -c "$config" -r 0 --cmdenv-express-mode=false \
            --result-dir="$out/results" > "$out/$config.log" || exit 1
    done
)
python3 connected.py --vectors "$out/results" "$out/connected.html" "$out"/*.log
echo "$out/connected.html"
```

Open the printed file in a browser. Choose **Domain** and a warning.
Select a stage or an event time to move the shared cursor. At **0.001×**
you can follow the submillisecond network events. At **0.25×** watch the
traffic response. For each sender, the gold mark shows where it
generated the latest Cooperative Awareness Message (CAM) received by
the rear car. The mark uses the recorded SUMO position before radio
encoding or rounding.

The orange arrows follow the selected warning. Choose **front** to see
submission, then **middle** and **rear** to see each acceptance. In the
Domain run the two receivers are only 0.167 microseconds apart. The station
buttons seek to the recorded times even when the clock rounds them to the
same millisecond reading. Only the rear acceptance feeds the command
timeline. Dashed teal arrows show CAMs received by the rear car during the
last second. Gold ticks can remain after those arrows fade.

```mermaid
flowchart LR
    D["Warning sent"] -->|"Packet tree ID"| R["Rear acceptance"]
    R -->|"Action ID and time"| C["CAN snapshot"]
    C -->|"Serial and generation time"| E["ECU and gateway"]
    E -->|"FlexRay slot"| A["Actuator"]
    E -->|"Ethernet copy"| M["Monitor"]
    A -->|"Owner and request order"| S["SUMO submission"]
    S -.-> V["Next measured speed"]
```

*The domain example joins packet observations across layers. The dotted
edge marks the next sample. Car following can also change the measured speed.*

Compare **ZonalLate** and **DomainLate** at 1.000 s. The front car
brakes at 898 ms in both. The zonal command reached the actuator before
the 900 ms update, so the rear speed is 14.955 m/s. The domain command
arrived at 902.146 ms. That car is still at 15 m/s at 1.000 s and slows
to 14.550 m/s at 1.100 s.

Choose **DomainOutage** to see an explicit drop. In **DomainCut** the
recorded isolation of branch 2 on channel A precedes delivery on B. In
**DomainCutSingle** the gateway sends on A alone and the actuator has no
observation. The optional `--vectors` directory supplies branch transitions
and configured Ethernet link failures. Each vector file must match its
log's run ID and the example seeds. Omit the option for a log-only replay.
Absent records alone cannot identify a fault.

**NoWarning** keeps the front car's 810 ms brake event and disables
the broadcast. Use it as the speed reference for the 810 ms cases. The
comparison checks the three initial vehicle samples and reports speed
differences only at matching sample times. Use the same road, seeds and run number throughout. A single
pair shows the response for that traffic realization.

Run `python3 -m unittest -v test_connected.py` here to check the joins,
missing observations and batched commands without a simulator.

## Inspect the motorway and gateway experiments

The replay connects three observations from the same highway simulation.
It shows which stations received a warning, when SUMO accepted the resulting
speed commands and how each vehicle's recorded speed changed. A second run
disables speed responses. A separate pair of in-vehicle network runs shows
the effect of a gateway outage.

![Interactive replay at first delivery, with the selected vehicle's speed, recently received messages, warning events and separate gateway timeline](replay.png)

## Generate the replay

The recording script selects debug mode. Use the
[extended INET build](../../../../README.md#extended-framework)
with its debug library and build RODAS with `make MODE=debug` from
the repository root. After `source setenv` in that directory, return
here and run the script with Python 3.11 or newer. Choose a new
directory for each comparison.

```sh
python3 replay.py /tmp/inet-motorway
```

Open `/tmp/inet-motorway/replay.html` in a browser. The page contains its own
data, drawing code and controls. No server or network connection is required.
`benchmark.md` lists the observed counts, paired speeds at 10 s, run commands,
revision and library digest. The directory also retains the input copies,
Cmdenv logs, vectors, CSV exports and recording metadata. To regenerate only
the page and report, run `python3 replay.py /tmp/inet-motorway --reuse`.
Each configuration has a separate `.csv.json` receipt. The replay verifies
the vector, its index and timestamp, the filter, the exporter build and the CSV
before reusing an export. Remove a receipt to regenerate that CSV. The replay
still reads each highway log once and checks the matched observations.
The inherited embedded configuration disables packet capture. Cmdenv may
report two unused PCAP filenames. The replay uses the logs and vectors.

## What the recording shows

The image shows an earlier recording. The counts and speeds here come from a
fresh run with OMNeT++ 6.5.0 and SUMO 1.25.0. They cover the full runs,
including vehicles that later left.

Six vehicles accepted the warning in both highway runs. The first acceptance
came at 4.250663 s. With responses enabled, SUMO applied all six requests at
4.3 s. By 10 s all six vehicles travelled at 16.67 m/s. In the control, those
same vehicles travelled at 34.807 to 38.000 m/s.

| Highway run | CAMs generated | CAM receiver events | DENM submissions | DENM acceptances | Speed reactions |
|---|---:|---:|---:|---:|---:|
| Enabled | 1,174 | 4,484 | 8 | 6 | 6 |
| Disabled | 1,182 | 4,159 | 8 | 6 | 0 |

| Gateway run | CAN sends | Gateway drops | Ethernet payloads verified | FlexRay slot 3 observations |
|---|---:|---:|---:|---:|
| Normal | 10 | 0 | 10 | 33 |
| Outage | 10 | 3 | 7 | 27 |

The gateway runs use a separate clock. `CanGateway` receives data on
the Controller Area Network (CAN), sends a copy to an Ethernet verifier
and writes a buffer for the next eligible FlexRay slot. The first three
gateway arrivals coincide with the outage. Slot 3 first
carries a non-null payload 30 ms later than in the normal run. This accounts
for the six fewer observations with a 5 ms FlexRay cycle.

## Follow an event

1. Select the vehicle to inspect. Press **First delivery** and set playback
   to **0.01×** to separate the forwarding decisions. The table shows the
   GeoBroadcast sequence number for each attempt and the DENM action ID on
   acceptance. The gold rings persist for 150 ms for visibility.
2. Choose a submission in **One warning · repeated submissions**. All eight
   copies have action ID 102/0. Only the copy submitted at 4.250 s has
   recorded acceptances. Select a station to inspect its arrival and speed.
   The solid orange arrows join the original sender to those receivers.
   Forwarders can lie between the endpoints. An empty list of acceptances
   alone cannot distinguish duplicate suppression from packet loss.
3. Toggle the reception overlays. Dashed curves link CAM and intersection
   message origins to the selected receiver for one second after reception.
   The one-second display window is a visualization choice. It does not
   change the model's validity checks. The table shows CAM age from the
   freshest generation time, and MAPEM and SPATEM age since reception.
4. Compare the selected vehicle's measured speed with the disabled control.
   Vehicle IDs match the runs even when their trajectories diverge. Choose
   **Expiry** to compare withdrawal of the application's request with the
   next SUMO command boundary.
5. Move the separate gateway cursor across 75 and 105 ms. The two conditions
   share ten CAN sends. The outage drops three arrivals while the other
   seven reach the Ethernet verifier. FlexRay can repeat its latest value
   across several cycles. A slot observation does not identify a CAN frame.

```mermaid
flowchart LR
    H["16 s highway<br/>Response enabled"] --> L["Cmdenv logs<br/>SUMO samples, CAMs and DENMs"]
    H --> V["Result vectors<br/>MAPEM, SPATEM and reactions"]
    C["16 s control<br/>Response disabled"] --> S["Vehicle speeds<br/>matched by SUMO ID"]
    L --> S
    V --> R["Highway replay<br/>time in seconds"]
    L --> R
    S --> R
    G["240 ms gateway<br/>normal and outage"] --> B["CAN, gateway, Ethernet<br/>and FlexRay vectors"]
    B --> T["Independent bus timeline<br/>time in milliseconds"]
    R --> P["Self-contained HTML<br/>and benchmark report"]
    T --> P
```

## Interpretation and limits

The map uses lane shapes from the input network and holds the last reported
SUMO sample between steps. Roadside positions match the highway configuration.
The map stretches the lateral axis so that adjacent lanes remain distinguishable.
Cars point along the recorded heading projected onto this map. Faded cars
represent unequipped traffic. The mast icons mark the fixed roadside units.
The replay embeds the icons so the page works offline.
CAM generation and reception use the same packet tree ID. The SUMO host
creation order supplies the vehicle vector index because the node manager
appends one entry per equipped vehicle. The only MAPEM and SPATEM source in
this configuration is the ramp station. Warning rings denote accepted actions
until expiration. A forwarding decision alone cannot establish reception at
the next hop.

Each condition uses run 0, seed set 0 and no warm-up. The highway uses SUMO
seed 42 and ITS-G5 profile 1. Counts cover each full run, without downsampling.
The events and stations within a run share simulation state. These paired
examples establish behavior for one traffic realization. They do not measure
population uncertainty or validate a driver response model. The two gateway
runs use their own clocks and traffic and have no causal path to the highway.
