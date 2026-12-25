# From a brake warning to a speed change

Why can a slower communication path produce the same braking curve?
The lead car brakes at 810 ms. The rear car receives a warning 0.248 ms
later. It can act directly or relay a command through its internal
networks. The second path takes an additional **1.898 ms**. Both commands
are ready before SUMO, the traffic simulator, accepts the next batch
at 900 ms. In both runs the first lower speed appears at 1,000 ms.

Read panels **A** and **B** together. A measures elapsed time from brake
engagement to each stage of the command path. B shows the rear car's
sampled speed. The direct and onboard paths overlap, as do the no-warning
and gateway-outage controls.

![Four panels showing the measured message delays, speed, overlapping warnings and platoon trajectories](response.png)

The three cars start at 15 m/s on a straight road, with 50 m between
front bumpers. The middle car does not relay the warning. It
provides a second sender in the overlap cases and becomes the rear car's
predecessor in the cruise control cases. SUMO still applies car-following
and acceleration constraints. The run measures simulated speeds and
communication timing, with no inference about stopping distances in real vehicles.

The [multi-event braking example](multi-event.md) follows two overlapping
warnings through CAN and FlexRay, including cancellation, lost commands
and repeated slots. It enables numbered commands separately from `Detailed`.

## Reproduce the figure and checks

Use the [extended RODAS build](../../../README.md#extended-framework),
embedded SUMO, Python 3 and Matplotlib. Start at the repository root.

```sh
source setenv
export RODAS_MODE=release
cd examples/automotive/connected
python3 check.py --plot response.png
```

The check runs 14 configurations at run 0 with OMNeT++ 6.5.0 seed set 0
and SUMO 1.25.0 seed 42. A second `Cancel` run changes the hold time to
check which warning the cancellation removes. Each run lasts 3 s except
the stop and crash cases, which last 2 s. The detailed runs simulate
individual FlexRay bits and take longer.

Use `--reuse` to check existing run 0 results. The cruise control checks
need `Stale.log`, `HeldPosition.log` and the corresponding
`camPositionSampled` vectors. The Detailed case also requires `denmReceived:vector(packetBytes)`
at `rear.denm` and the matching `Detailed.elog`. The checker follows the
original packet through the direct front-to-rear transmission. It reports
the interval from transmission start to rear DENM receipt separately from
the interval that starts at brake engagement.
Regenerate older results that lack this evidence. To inspect only the
detailed case, run `rodas --release -u Cmdenv -c Detailed -r 0`.

## A and B. Delivery and actuation

`EmergencyBrakeApp` asks the lead car to brake and uses `DenmService`
to broadcast a Decentralized Environmental Notification Message (DENM).
In `Direct`, the rear car's `DenmHazardResponseApp` requests a speed
limit immediately. In `Detailed`, `BrakeCanApp` puts a command on the
Controller Area Network (CAN), a shared bus inside the car. A gateway
copies it to FlexRay, where each sender has a scheduled transmission
slot. `BrakeActuator` waits for that slot before requesting the limit.

```mermaid
sequenceDiagram
    participant L as Lead car
    participant V as Rear ITS station
    participant G as CAN gateway
    participant F as FlexRay actuator
    participant S as SUMO
    L->>V: Brake DENM at 810 ms
    alt Direct
        V->>S: Queue target 0 m/s at 810.248 ms
    else Detailed
        V->>G: CAN ID 0x100 arrives at 810.466 ms
        G->>F: Slot 3 on A arrives at 812.146 ms
        F->>S: Queue target 0 m/s
    end
    Note over S: Publish 900 ms sample, then submit target
    S-->>V: At 1000 ms, 14.55 m/s
```

The [brake source](../../../src/rodas/applications/its/sumo/EmergencyBrakeApp.cc)
requests a zero speed target for one second. The warning has a 250 m destination radius
and remains valid for one second. The [RODAS source configuration](../../../src/rodas/applications/its/sumo/EmergencyBrakeApp.ned)
uses cause 99 (dangerous situation) and subcause 1 (emergency electronic
brake engagement) from the ETSI common data dictionary V2.4.1. The trigger time, radius,
zero-offset trace point and braking response are choices for this experiment.

| Configuration | Rear control path | Minimum speed |
|---|---|---:|
| Control | Same lead braking with broadcast disabled | 15.0 m/s |
| Direct | Apply the warning until it expires | 10.5 m/s |
| Detailed | CAN, gateway, FlexRay, one-second actuator hold | 10.5 m/s |
| Outage | Drop CAN input from 800 ms inclusive to 900 ms exclusive | 15.0 m/s |
| StopActuator, CrashActuator | Interrupt the actuator at 1.05 s | 14.1 m/s |

The [gateway](../gateway/) accepts a command of eight 0xAA bytes and copies them
to Ethernet and FlexRay. The actuator checks the bytes in the first matching
slot. Later repetitions cannot extend its hold. This is a fixed command for
one incident per run. It does not encode a general multi-event brake protocol.
The Ethernet endpoint observes the command independently. The 218 µs from
the CAN sender to the gateway includes CAN transmission. The subsequent
1.680 ms includes the wait for the FlexRay slot and delivery to the host.

At 900 ms `SumoScenarioManager` first publishes the newly sampled speed and then submits the queued limit. SUMO applies its acceleration
constraints, so a target of zero produces a gradual slowdown. In both
cases the minimum was 10.5 m/s at 1.9 s. If one command missed the
900 ms boundary, the two curves could diverge.

## C. Independent warning lifetimes

The action identifier combines the sending station and a sequence number.
Both senders use sequence zero, so the receiver must keep track of the
station as well. The first brakes at 810 ms and the second
at 1210 ms. `Overlap` releases the two actions at 1810 and 2210 ms.
`Cancel` sends the first cancellation at 1310 ms. In both runs the final
release occurs at 2210 ms. The warning counts differ in panel C, yet
the rear car reaches 8.7 m/s at 2.3 s in both cases. One active warning
is enough to keep the cap in force. In `Timed` each warning starts its
own 600 ms hold at receipt. The last hold ends at about 1.810 s and
the minimum speed rises to 10.5 m/s.

In `Behind` the rear car brakes. The middle car ignores the warning
because its source is behind it. The straight
corridor test uses heading at receipt and a lateral tolerance of 5 m.

## D. Cooperative cruise control

In `Platoon`, a line of three cars, `CooperativeCruiseControl` uses fresh
Cooperative Awareness Messages (CAMs) from the car immediately ahead.
There is no brake broadcast. Desired front-to-front spacing is 7 m plus three seconds of the follower's speed.
For a spacing error of −2 m, the two-second correction time reduces the
requested speed by 1 m/s relative to the reported predecessor speed. Targets
are limited to 0–15 m/s. This proportional controller assumes the same
straight lane and uses the reported position without delay compensation.

In panel D the lead, middle and rear cars reach minima of 10.50, 12.22
and 13.15 m/s at 1.9, 2.1 and 2.3 s respectively. The two followers first
slow down at the same sample, 1.2 s. Their speed targets depend on spacing
as well as the speed reported by the car ahead.

`Stale` shortens the maximum CAM age from 600 to 80 ms, forcing withdrawal
between reports. `HeldPosition` repeats this case with the middle vehicle
reading its position every 37 ms. For example, the first CAM uses the fix
from 1.073 s when it transmits at about 1.086 s. The rear vehicle must
withdraw its target at 1.153 s, 80 ms after the fix. The
[trace check](../../../python/rodas/automotive/cam_trace.py) compares
the time and coordinates read from the position provider with the
values carried in the received CAM. It matches copies using the packet
tree ID. SUMO may have last updated the underlying position earlier.

`Arbitration` combines cruise control and a direct warning.
Cruise updates continue during the brake hold. The lowest target wins and
the observed speed matches `Direct`. The three-second trajectory demonstrates
the feedback path. It cannot establish platoon stability under sustained
loss or many vehicles.
