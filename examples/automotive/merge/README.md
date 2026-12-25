# How a car uses motion reports to make room at a merge

Two cars approach a shared lane. The car already on the main road
(the mainline) has priority. It can slow down to let the car on the
entrance ramp enter first. A Cooperative Awareness Message (CAM) carries
the ramp car's position and speed. It makes no promise that the car
will take the offered gap.

Compare **crossing order** with **time to cross**. In this experiment an 8 s target gap reversed
the crossing order and delayed the mainline vehicle by 6.4 s. The ramp
vehicle crossed at the same time as in the control. A smaller 4 s target
delayed both vehicles and the ramp vehicle came to a stop.

![Measured approach speeds for the control, 4 s target and 8 s target](merge.png)

Each line ends at the last speed sample before the front bumper crosses
the start of the shared lane. Vertical lines mark the first SUMO sample
at or beyond the crossing, 161.8 m along the X axis. Both vehicles start
at 15 m/s. SUMO samples the positions every 100 ms.

| Configuration | Mainline crossing | Ramp crossing | Mainline minimum speed | Ramp minimum speed |
| --- | ---: | ---: | ---: | ---: |
| `Control` | 9.6 s | 11.3 s | 15.00 m/s | 6.17 m/s |
| `ShortGap`, 4 s target | 15.6 s | 18.4 s | 2.05 m/s | 0.00 m/s |
| `Cooperate`, 8 s target | 16.0 s | 11.3 s | 5.55 m/s | 6.17 m/s |

## How a vehicle yields

```mermaid
flowchart LR
    R["Ramp vehicle<br/>station 11"] -->|"CAM over ITS-G5"| C["Mainline station 10<br/>CamService"]
    C -->|"Peer identity, position,<br/>generation time and speed"| A["CooperativeMergeApp"]
    M["Mainline SumoMobility"] -->|"Local position and speed"| A
    A -->|"Speed target or withdrawal"| M
    M -->|"Lowest active target"| S["SUMO<br/>priority junction"]
    S -->|"100 ms traffic samples"| M
    S -->|"100 ms traffic samples"| R
```

[CooperativeMergeApp](../../../src/rodas/applications/its/sumo/CooperativeMergeApp.cc)
listens to `CamService` on the mainline car. It calculates the ramp
car's distance to the junction from the reported position, divides by
the reported speed and adjusts for the age of the position at the last
traffic sample. To arrive later, the mainline car adds the desired gap
to that time and divides its own remaining distance by the result.
It caps the requested speed at its current speed. SUMO
still applies acceleration, car-following and priority rules.

For example, with a fresh report, 120 m left on each approach and both cars
moving at 15 m/s, the peer is about 8 s away. An 8 s target gap gives a mainline
target of 7.5 m/s. Actual separation can differ. The app withdraws its
request when the peer passes the merge point, stops or sends no fresh
report.

Look at `mergeApproachSpeed` on the ramp and `mergeTarget` on the mainline.
The distinction between the requested cap and the measured speed explains
why the three curves differ.

- In **Control**, the mainline application accepted 34 reports but made
  no speed requests. It crossed first.
- In **ShortGap**, the ramp speed reached zero at 10.1 s. The next report
  advertised 0 m/s. At 10.186 s the mainline application received it and
  recorded −1, withdrawing the cap. The mainline car regained speed and
  crossed first. Compared with Control the cars took 6.0 and 7.1 s longer
  to cross, respectively.
- In **Cooperate**, the ramp car crossed first. The achieved gap was
  16.0 − 11.3 = 4.7 s, even though the controller aimed for 8 s.

These two settings explore sensitivity to the requested gap on short,
nearly straight approaches toward increasing X. The model assumes a known
peer, a common time origin and one merge point. It estimates distances
in the horizontal plane. It does not negotiate a reservation or choose
a lane. A single deterministic traffic demand and seed cannot establish
a generally preferable gap.

## Reproduce the comparison

Use the [extended RODAS build](../../../README.md#extended-framework).
Source `setenv` at the repository root, then run in this directory.

```sh
rodas --release -u Cmdenv -c Cooperate -r 0 '--*.sumoManager.backend="embedded"'
RODAS_MODE=release python3 check.py "$(mktemp -d)" --plot merge.png
```

The check runs seven 21 s configurations with seed set 0 and SUMO seed 42.
The recorded comparison used embedded SUMO 1.25.0 and OMNeT++ 6.5.0.
The INI defaults to TraCI, which runs SUMO in a separate process.
The commands above use the embedded library. Add `--backend traci` to
the Python command to use the separate process.
The figure uses Matplotlib. Omit `--plot` to run the assertions alone.

`Stale` rejects reports that are too old. `WrongPeer` expects a different
sender. Both reproduced the control speeds and crossing times. In
`Expire`, the application withdraws the target 180 ms after the position
sample. Both `Expire` and `HeldPosition` gave crossings at 16.2 s for the
mainline car and 19.3 s for the ramp car.
In `HeldPosition`, the ramp vehicle samples its position every 37 ms.
The first CAM carries the 1.073 s fix at about 1.086 s. The mainline
vehicle withdraws its initial advice at 1.253 s. The
[trace check](../../../python/rodas/automotive/cam_trace.py) decodes the
timestamp and coordinates from received bytes and matches them to the
provider read. The check measures age since the position request, which
can differ from age since SUMO updated its mobility state.
The common ITS time origin of 64,000 ms places the 16-bit CAM timestamp
wrap 1.536 s into each run.

The [road network](merge.net.xml) was generated with SUMO netconvert 1.25.0.

```sh
netconvert -n merge.nod.xml -e merge.edg.xml -o merge.net.xml
```
