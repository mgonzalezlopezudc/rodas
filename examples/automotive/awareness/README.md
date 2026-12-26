# Pedestrian, roadside sensor and stopped traffic reports

The pedestrian starts sending position reports at 0.1 s. The roadside sensor
first sees the same person at 3.8 s. For most of that gap the pedestrian is
still walking toward the edge of the sensor's range.

The pedestrian's `VamService` broadcasts position and speed in a vulnerable
road user awareness message (VAM). The roadside `PerceptionService` samples
motion independently. Its collective perception messages (CPMs) list the
objects inside the sensor radius.

There is also a third path. The roadside `CamStoppedVehicleDetector`
listens to Cooperative Awareness Messages (CAMs) from vehicles. A sustained
stop can trigger `DenmService` to send a Decentralized Environmental
Notification Message (DENM) to the surrounding area. This warning depends
on received CAMs, even when the sensor sees the same vehicle.

```mermaid
flowchart LR
    P["Pedestrian mobility<br/>1.5 m/s"] --> V["Pedestrian station<br/>VAM every 500 ms"]
    P -. "Ideal sensing within 10 m" .-> S["Roadside station<br/>CPM every 500 ms"]
    C["Vehicle mobility"] -. "Ideal sensing within 10 m" .-> S
    C --> A["Vehicle station<br/>CAM"]
    A -->|"ITS-G5 radio"| D["Roadside detector<br/>Low speed for 3 s"]
    D -->|"Stop or group qualifies"| H["Stationary vehicle<br/>DENM"]
    V -->|"Single hop"| R["Receiver<br/>Reported position, speed and age"]
    S -->|"Single hop"| R
    H -->|"GeoBroadcast"| R
```

Dashed arrows show direct mobility samples available to the simulated sensor.
The three paths to the receiver use ITS-G5. The sensor has no access to the
pedestrian's transmitted messages when making its own observations.

Use the [extended RODAS build](../../../README.md#extended-framework).
After sourcing `setenv` in the repository root, run from this directory.
The first command saves one run for inspection. The second runs all
five configurations in a temporary directory.

```sh
rodas --release -u Cmdenv -c Stopped -r 0
python3 check.py
```

## Count reports and objects separately

In `Stopped`, compare `reportReceived:count` at `receiver.vam` and
`receiver.cpm` with `reportedObjects:sum` at `receiver.cpm`. Each service
delivers 12 reports. The receiver gets 17 object observations from the
roadside reports alone. Here is how they add up.

- The pedestrian starts at x = 25 m, walks at 1.5 m/s and sends a
  self-report every 500 ms starting at 0.1 s.
- The roadside sensor at x = 40 m samples every 500 ms starting at 0.3 s.
  The pedestrian reaches the edge of its 10 m range at about 3.33 s,
  between samples. The first detection at 3.8 s leaves five observations
  through 5.8 s.
- The parked car at x = 45 m appears in all 12 samples. The last five
  reports contain both objects, giving 12 + 5 = 17 observations.

Each configuration ran for 6 s with OMNeT++ seed set 0. The object column
counts entries in received CPMs. The warning column counts received DENMs.

| Configuration | Changed condition | Pedestrian reports | Roadside reports | Object observations | Warnings |
|---|---|---:|---:|---:|---:|
| Stopped | One stationary vehicle sends CAMs | 12 | 12 | 17 | 1 |
| Moving | The vehicle travels at 5 m/s | 12 | 12 | 7 | 0 |
| NoContinuity | A 400 ms CAM timeout and 1 m sensor radius | 12 | 12 | 0 | 0 |
| Queue | Two stationary CAM senders 10 m apart, 15 m grouping radius | 12 | 12 | 17 | 2 |
| Separate | The same senders, 5 m grouping radius | 12 | 12 | 17 | 0 |

In `Moving` the car leaves sensor range after just two observations,
so the total falls to seven. In `NoContinuity`, the sensor still sends
12 reports even though all are empty. Separately, each gap between vehicle
CAMs exceeds 400 ms, so the detector cannot establish a continuous stop.

These are deterministic runs on a short link. The simulated sensor reads
position and velocity directly, without obstruction or noise. Reports
travel over ITS-G5 using the Basic Transport Protocol (BTP-B) and
single-hop GeoNetworking. The pedestrian uses linear mobility and the existing station
router, with CAM generation off. The experimental service does not change
the router's station type. Sensor targets are configured at initialization.
Deleted targets are skipped. New arrivals require a new configuration.

## What triggers a warning

The detector requires CAMs at or below 0.5 m/s spanning at least 3 s, with
no observed gap above 2 s by default. It counts distinct station IDs with
fresh, sustained stops near the current report.

In `Queue` and `Separate`, the receiver also sends CAMs.
Two stopped cars 10 m apart qualify as a pair within a 15 m radius,
so both trigger warnings. A 5 m radius excludes the other car, so neither
qualifies. The sensor still tracks the same two targets in both cases.
This rule estimates whether there is a queue. It cannot distinguish
lanes, cars waiting at a red light or parked vehicles.

Each qualifying station can cause one warning per validity interval.
The warning includes the previous reported position. Its fields for
height change and the reason for stopping are marked unavailable. Speed
alone cannot explain why a vehicle stopped. Warnings lapse after 30 s by default. Motion resets the
observation interval and does not send an early cancellation.

## What goes over the radio?

The pedestrian sends [ETSI TS 103 300-3 V2.4.1 VAM](../../../doc/project/design/its-g5-vam.md)
on BTP-B port 2018. It sends its geographic position and a speed of
150 cm/s every 500 ms. The receiver converts the position back into
scene coordinates for the centimetre-resolution statistics. The first
report and every fourth report after it include the pedestrian profile.

The CPM here uses a private RODAS layout on port 60002. Both services
use a one-second single-hop packet lifetime. The table describes only
the experimental CPM. Each integer is big-endian.

| Field | Bytes | Meaning |
|---|---:|---|
| Version and kind | 1 + 1 | Version 1, kind 2 |
| Sender | 4 | Configured station ID |
| Sample time | 8 | Elapsed simulation milliseconds, truncated |
| Count | 1 | 0 through 48 objects |
| Object ID | 4 | One-based index in the sensor's target list |
| x, y, vx, vy | 4 each | Scene position in cm and velocity in cm/s, rounded then biased by 2³¹ |

Repeat the last two rows once per object. A receiver records packet age and
the number of objects per report, followed by one ID, position and horizontal
speed sample per object in message order. The receiver only learns the reported
state over the radio. An application comparing reports must account for the
sender-local object IDs.
