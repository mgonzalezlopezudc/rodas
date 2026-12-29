# Automotive experiments and implementation report

The rear car gets the warning in less than a millisecond. Its brakes get the
command nearly two milliseconds later. Yet the first drop in speed appears
**190 ms** after the car ahead started braking.

Start with [connected braking](connected/) to follow the warning through the
radio, the vehicle network and the road traffic simulator (SUMO). Then move
the warning closer to a traffic update in the [vehicle platform](platform/)
and change where the car processes it.

[Five communication experiments](communications.md) follow a roadside
observation, a protected brake command, two priority requests, a wheel
sample and a diagnostic read. Each includes the run configuration and
a trace showing how the outcome was measured.

[Synchronization and J1939 transport](timing-transport.md) follow two
timing effects. A clock falling behind can let a wheel sample through
earlier. A faster record transfer can delay more brake frames.

## Choose an experiment

| Question | Example | What to compare |
| --- | --- | --- |
| Who gets to use a shared bus? | [CAN](../can/) and [LIN](lin/) | Identifier priority on the Controller Area Network (CAN) and scheduled responses on the Local Interconnect Network (LIN) |
| How long can a gateway wait? | [CAN over Ethernet](acf/) | Batch size, Ethernet time and delivery deadlines across two CAN buses |
| Can a sleeping controller meet a 2 ms budget? | [Integrated vehicle](vehicle/) | One brake snapshot through two CAN FD buses, a shared uplink, wake-up and authentication |
| Will camera traffic delay a command? | [Stream policing](policing/) | Burst admission, wheel deadlines and CAN batching |
| Does another observer help? | [Pedestrian perception](perception/) | Local detection, roadside and moving CPMs, occlusion and braking |
| Can the car stop before the crossing? | [Cooperative emergency braking](emergency/) | Follow a roadside observation through CAN FD and Ethernet to a measured stop in the [interactive replay](../../showcases/automotive/emergency/index.html) |
| Can the car brake again after pulling away? | [Signalized intersection](intersection/) | Inspect two encounters, signed reports, verification overload and radio contention in the [junction replay](../../showcases/automotive/intersection/index.html) |
| When do two moving footprints overlap? | [Crossing prediction](prediction/) | Examine the [paired trajectories](../../showcases/automotive/prediction/index.html) and vary the reporting schedule |
| What if roadside reports disagree? | [Urban corridor](urban/) | Compare the accepted sources across two traffic loads |
| Can a command survive a gateway outage? | [Braking under faults](brakefaults/) | Compare the brake onset and clearance with one or two gateway paths |
| Should the vehicle keep braking when reports stop? | [Degraded perception](resilience/) | Compare four policies and inspect each packet in the [synchronized replay](../../showcases/automotive/resilience/index.html) |
| Which controllers wake up? | [CAN management](management/), [door wake-up](wakeup/) and [UDP service](recovery/) | Logical active time and confirmation latency |
| Which port acknowledges after startup? | [Receiver readiness](readiness/) and [door unlock](unlock/) | Wake filtering, retries, service confirmation and controller energy |
| What survives a restart? | [Freshness](freshness/) | Wrap, acceptance window, replay, interrupted processor jobs and counter exhaustion |
| Can a command expire during verification? | [Onboard authentication](authentication/) | Source bytes, processor load, integrity checks and brake decisions |
| How early must a speed limit arrive? | [Roadwork advice](ivim/) and [physical sign](sign/) | Cancellation, entry speed and concurrent braking |
| Which bus and schedule suit the workload? | [Vehicle edge](edge/) and [backbone](backbone/) | PLCA, CAN FD, shaping, preemption and clock selection |
| Can a trailer resume a transfer? | [Address and diagnostic controls](trailer/) and [reconnection](reconnect/) | Address conflict, partial data and fresh broadcasts |
| Does a system description reproduce the same run? | [ARXML and OpenSCENARIO](import/) | CAN captures and SUMO trajectories |
| Why does a warning disappear? | [Experimental sidelink](sidelink/) | Resource overlap, half duplex, range and ITS-G5 controls |
| What if a frame arrives too late for its slot? | [FlexRay](../flexray/), [gateway](gateway/) and [schedule import](fibex/) | Reception times, slot numbers and which update reached the listener |
| What do individual bytes mean? | [Vehicle signals](signals/) and [diagnostic protocols](signals/protocol-profiles.md) | Encoded values, CAN identifiers and service replies |
| Can a controller find a service yet receive no reply? | [SOME/IP](someip/) | Discovery offers, calls and timeouts |
| Can processing delay change a trip? | [Electronic control unit (ECU) scheduling](ecu/) and [vehicle platform](platform/) | Task completion, command delivery and the first lower speed sample |
| How do cars learn about each other? | [Traffic awareness](awareness/) and [cooperative merging](merge/) | Which objects a message reports and when a driver withdraws a speed request |
| Who benefits when cars exchange warnings? | [Connected braking](connected/) and [traffic signals](../../showcases/wireless/itsg5/sumo/) | Waiting time and trip duration for each road user |

For the wireless driving examples use the [extended RODAS build](../../README.md#extended-framework).
The individual guides give commands and parameters for each comparison.
The [interactive replay](../../showcases/wireless/itsg5/replay/#follow-one-warning-through-the-vehicle)
lets you pause at each step from radio reception to motion.

## Compare three controller layouts

In the [50-run benchmark](platform/measurements.csv), the same three cars
use different onboard networks. The distributed layout processes the
command at the actuator. A domain controller groups related functions,
such as braking. A zonal layout collects data by physical location and
forwards it to a central computer.

Read the actuator times against the SUMO update at **900 ms**. When the
lead car braked at 898 ms, the distributed and zonal commands arrived
just before that update. The domain controller had to wait for its
FlexRay transmission slot and missed the update. The first lower speed
appeared at 1.1 s instead of 1.0 s.

![Measured actuator timing, speed response, SUMO steps and FlexRay cycles](platform/timing.png)

The [study index](platform/consolidation.md) explains how to reproduce
and resume all twelve campaigns. Use the linked reports for the full
published comparisons and their traffic assumptions.

| Study | Question |
| --- | --- |
| [Incident timing](platform/phase-study.md) | How often does a command miss the next traffic update as braking starts at different points in a cycle? |
| [Braking under load](platform/braking.md) | How much farther does the rear car travel when it waits for the bus, processor or receiver? |
| [Rear-end contact](platform/clearance.md) | Can one missed traffic update determine whether the cars touch? |
| [Repeated warnings](platform/resilience.md) | Can a later copy arrive in time when fading or interference disrupts the first transmission? |
| [Adaptive repetition](platform/adaptive.md) | How does changing the interval between warnings affect radio access and contact? |
| [Stopping margin](platform/risk.md) | Can reported speeds and distances identify the most urgent warning? |
| [Braking capability](platform/capability.md) | What happens when estimates of the cars’ braking limits are inaccurate? |
| [Delivery deadlines](platform/deadline.md) | Which warning schedule works best for a fixed amount of radio airtime? |
| [Processor queues](platform/queueing.md) | What changes if a brake task interrupts background work? |
| [Congestion timing](platform/onset.md) | How quickly does a measured rise in radio traffic reach the sender's scheduling decision? |
| [Local congestion](platform/localbusy.md) | Can the sender distinguish competing traffic from an inaccurate advance warning about it? |

## Reading the network diagrams

The [live Qtenv guide](visualization.md) lists configurations, useful pause
times and the signals behind the arrows and bus panels. It also shows how
to add the RODAS display modules to another network built with INET.

| Qtenv icons | What to follow |
| --- | --- |
| ![Vehicle](../../images/automotive/realistic/vehicle.png) ![Pedestrian](../../images/automotive/realistic/pedestrian.png) ![Roadside station](../../images/automotive/realistic/roadside.png) | In [traffic awareness](awareness/), the roadside station observes the car and pedestrian. |
| ![Gateway](../../images/automotive/realistic/gateway.png) ![ECU](../../images/automotive/realistic/ecu.png) ![Monitor](../../images/automotive/realistic/monitor.png) | The [gateway](gateway/) forwards CAN data to FlexRay and an Ethernet monitor. Some configurations also model processing time on an electronic control unit (ECU). |
| ![LIN master](../../images/automotive/realistic/controller.png) ![Door](../../images/automotive/realistic/door.png) ![Mirror](../../images/automotive/realistic/mirror.png) ![Lamp](../../images/automotive/realistic/lamp.png) | In [LIN body electronics](lin/), the master schedules the controllers shown by their vehicle parts. |
| ![Client](../../images/automotive/realistic/client.png) ![Server](../../images/automotive/realistic/server.png) | In [SOME/IP](someip/), the laptop discovers the service offered by the server. |

The examples use the realistic icons by default. To change one node's
appearance, choose a set in its NED display string. All three sets share
the same icon names and size tags.

| Icon set | Small gateway | NED display string |
| --- | --- | --- |
| [Realistic](realistic.png) (default) | ![Realistic gateway](../../images/automotive/realistic/gateway_s.png) | `@display("i=automotive/realistic/gateway;is=s")` |
| [Prism](prism.svg) | ![Prism gateway](../../images/automotive/prism/gateway_s.png) | `@display("i=automotive/prism/gateway;is=s")` |
| [Original](icons.svg) | ![Original gateway](../../images/automotive/gateway_s.png) | `@display("i=automotive/gateway;is=s")` |

## Connected vehicle experiment

The lead car sends a Decentralized Environmental Notification Message
(DENM), a warning about an event in a particular area. In this example
the event is emergency braking. The rear car can request a lower speed
directly or send a command over CAN and then FlexRay. FlexRay gives
the transmitter a recurring time slot. Compare the time spent waiting
for that slot with the wait for the next SUMO update.

The [state-of-the-art review](research/README.md) compares 16 research
questions with published work and identifies experiments that could
distinguish competing explanations for the results below.

```mermaid
flowchart LR
    A["Lead car<br/>electronic brake"] --> B["ITS-G5<br/>DENM 99 / 1"]
    B --> C{"Rear vehicle"}
    C -->|Direct| S["SUMO target selection"]
    C -->|Detailed| D["CAN 0x100<br/>8 bytes"]
    D --> G["Gateway"]
    G --> F["FlexRay A<br/>slot 3"]
    F --> R["Brake actuator"]
    R --> S
    G --> E["Ethernet monitor"]
    S --> T["Sampled speed<br/>every 100 ms"]
```

In the first 3 s run, braking started at 810 ms. The command reached the
rear CAN sender at 810.248 ms and the FlexRay actuator at 812.146 ms.
The Ethernet monitor is a separate observer. The actuator reads the first
eight bytes of a valid slot before applying its one-shot hold.

![Measured communication and control timing in the connected vehicle example](connected/response.png)

The direct and onboard traces coincide in panel B because both commands
reached the same 100 ms traffic step. Removing the warning or dropping the
one CAN command produced the same constant speed. Panel C separates each
action's expiry from cancellation and a timed release. Panel D shows a
separate run using predecessor speed and position reports. All panels use
run 0, OMNeT++ seed set 0 and SUMO seed 42. [Run the 14 configurations](connected/).

The extra 1.898 ms inside the car did not change the first speed sample
in this run. Compare the 898 ms incident above to see why the position
of the event within the traffic step matters.

## 1. Track overlapping hazards and arbitrate speed targets

Two stations can both send a warning with sequence number zero.
`DenmService` identifies an action by its origin and sequence number.
In `Overlap` the two warnings expire separately. In `Cancel` the lead car
cancels its own warning, while the middle car’s remains active. Both runs
reached the same minimum rear speed of 8.7 m/s.
[Numbered brake commands](connected/multi-event.md) show how the gateway
passes this combined state to the actuator.

`SumoMobility` chooses the lowest active speed limit. SUMO still enforces
the vehicle's acceleration and following constraints. The optional
direction filter uses the vehicle's heading at reception and assumes
a straight road. It cannot recognize a bridge crossing another road.

## 2. Deliver diagnostic and signal data

[Unified Diagnostic Services (UDS)](signals/protocol-profiles.md) lets a
client read a value from a controller. ISO-TP carries the reply over CAN
and reassembles messages that span several frames. Compare the CAN
identifier with the data identifier inside the request. In J1939, part
of the CAN identifier itself identifies the message group.

The [DBC example](signals/) uses a signal database to encode values into
bytes. The [FIBEX importer](fibex/) instead describes when frames can be
sent. In the 240 ms passive-bus comparison, the listener received the
same 36 frames in slot 3 and five in slot 87 with the imported and
original schedules.

## 3. Observe pedestrians and stopped vehicles

The [awareness example](awareness/) compares a pedestrian's own reports
with an independent roadside sensor. The receiver accepted 12 reports
of each kind in every 6 s run. In `Stopped` the sensor saw the car 12
times and the pedestrian five times. A separate detector used vehicle
motion reports to generate one warning. Two stopped cars triggered two
warnings when grouped within 15 m and none with a 5 m grouping radius.
The pedestrian and sensor reports use experimental message formats.

## 4. Forward CAN frames and interrupt gateway input

The [gateway](gateway/) uses a standard-format eight-byte Classical CAN
input. It copies each accepted frame to a FlexRay buffer and an Ethernet
monitor. In `General`, all ten frames reached the gateway 218 µs after
release. The Ethernet verifier checks the eight useful bytes inside the
46-byte padded payload. A 30 ms ingress outage removed three of ten
updates. Both FlexRay peers still received a frame in each scheduled slot.
Time-aware shaping delayed each Ethernet packet by 282 microseconds in
the selected gate schedule.

![Measured gateway ingress, queueing and delivery times](gateway/timing.png)

## 5. Compare obstruction models

SUMO supplies each vehicle's position. A type map selects the size of
its body and cabin in the radio model. The [coverage study](../../showcases/wireless/itsg5/coverage/)
sampled the same grid at four instants in four traffic scenarios. All 59,696
power samples matched across the embedded and TraCI backends. At 850 ms,
354 of 3,731 paths were attenuated by one car and 1,298 by one truck.
The solid aluminium model can reduce computed power to zero. The
probe measures power at each location. To estimate delivery rates you
would also need to transmit and decode packets.

![Received power by traffic density and configured vehicle geometry](../../showcases/wireless/itsg5/coverage/coverage.png)

## 6. Measure intersection trade-offs

The [intersection study](../../showcases/wireless/itsg5/sumo/README.md)
compared no advice, perfect information and live signal messages. With the
same approach traffic, red-phase advice reduced waiting from 3.1 to 0.4 s.
The 31.6 s trip still included one stop. A separate two-light experiment
reduced the emergency trip from 35.5 to 20.4 s and increased each crossing
trip from 20.4 to 35.6 s. When reception was blocked, both experiments
reproduced the trip and waiting times of their respective controls.
These results describe one arrival pattern.

![Approach speeds, waiting time and trip durations for the matched traffic simulations](../../showcases/wireless/itsg5/sumo/intersection-results.png)

## 7. Check scheduled traffic and service discovery

The [LIN](lin/) monitor accepted four frames in 41 ms. Suppressing one
publisher or corrupting the other publisher's checksum left two valid
frames. The [SOME/IP](someip/) unicast example completed two echo exchanges
separated by offer expiry. Missing replies and wrong method IDs each led
to two timeouts. A mismatched service instance yielded no accepted offers.
Compare the discovery and method counters to tell these failures apart.

## 8. Close the vehicle control loop

The [brake source](../../src/rodas/applications/its/sumo/EmergencyBrakeApp.cc)
encodes an emergency electronic brake warning as cause 99, subcause 1.
In the [connected example](connected/), the rear car first slowed at
1.000 s, 190 ms after the event. In `StopActuator` and `CrashActuator`,
the actuator withdrew its request at 1.05 s. The rear car's minimum speed
was 14.1 m/s, compared with 10.5 m/s when the actuator remained active.

The [speed control guide](../../tests/misc/sumo/SumoSpeedControl.md)
also covers how a previous request becomes active again when a stricter
speed limit is withdrawn.

## 9. Compare cooperative merging policies

The [merge study](merge/) used seven 21 s runs on a fixed approach. Without
cooperation the mainline and ramp vehicles crossed at 9.6 and 11.3 s.
A 4 s requested gap delayed both to 15.6 and 18.4 s. An 8 s target let the
ramp vehicle go first at 11.3 s, delaying the mainline vehicle until 16.0 s.
The requested gap is a control input. SUMO decides actual right-of-way.

![Approach speeds and measured merge crossings](merge/merge.png)

## 10. Replay the original motorway and gateway experiments

The [interactive replay](../../showcases/wireless/itsg5/replay/) synchronizes
vehicle movement, received reports and warnings on the highway. Six vehicles
reacted in the enabled run. All six were traveling at 16.67 m/s at 10 s,
versus 34.807 to 38.000 m/s with responses disabled. The vehicle interior
view uses a separate 240 ms gateway experiment. Its timeline cannot explain
the highway speed difference.

![Highway replay and vehicle awareness display](../../showcases/wireless/itsg5/replay/replay.png)

## 11. Reproduce the results

Use the linked example instructions for the current build. The connected
comparison exports 190 vectors from 14 configurations and separately
checks a second `Cancel` run. The merge comparison gave the same crossing
times with embedded SUMO and the separate TraCI process. Agreement
under the same conditions cannot tell us how much the result varies
across different traffic patterns.

## Historical implementation and verification notes

The original integrated INET work started at `5b1f140f95`. The responder
used one hazard flag and the expiry signal carried only a sequence number.
The revised signal kept the scalar value and added the full action ID.
The original diagnostic work also corrected an ISO-TP loop by identifying
the reassembled payload as an incoming indication. The [DENM protocol
test](../../tests/protocol/itsg5/DenmDissemination.test) used a 54-byte
braking example from an independent ASN.1 encoder.

The following notes describe the earlier **debug build of the integrated
branch**. Its original connected comparison covered 13 configurations
and 173 vectors. The current RODAS launcher and the additional
`HeldPosition` configuration are described above.

The original gateway depended on the FlexRay demonstration host. The SOME/IP
example used the loopback interface in a standard host. Isolated feature checks
caught both dependencies. The feature upgrade kept dependent models
disabled when a saved profile excluded their prerequisites. Three
upgrade tests passed. Minimal profiles were checked with NED exclusions
and the full debug library, plus selected syntax-only compilations.

| Verification | Evidence |
|---|---|
| Vehicle speed and signal advice | Two test files passed, including 14 speed-control runs covering both backend settings and scripted arbitration |
| Radio and geometry | Two environment fixtures passed, including configured and fallback geometry |
| LIN and SOME/IP | Eight protocol runs and nine example runs passed |
| DBC and FIBEX | Eight Python unit tests passed |
| Documentation | All 13 Mermaid diagrams rendered to SVG. All local file links checked in the changed guides resolved |
| Build and structure | Debug library linked. NED syntax and architecture checks passed in all ten changed source areas |

The historical checks used OMNeT++ 6.5.0 and SUMO 1.25.0 on Linux.
Release builds, full reduced-feature linking, repository-wide regression
campaigns and independent interoperability checks for the new protocol
profiles were outside that earlier verification.
