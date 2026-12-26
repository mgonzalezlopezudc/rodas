# RODAS automotive communications implementation plan

**Archived on 26 December 2026.** The five simulation experiments landed in
`08684f94685b`. The [implementation review](../../tests/reports/black-box/13/README.md)
records the subsequent fixes, evidence and remaining limits. The starting
revision was `cdea88ad4172`. The original design and acceptance targets
below describe the intended experiments. Use the
[experiment guide](../../examples/automotive/communications.md) for the actual
configuration names and the [illustrated walkthrough](../../showcases/automotive/communications/doc/index.rst)
for the captures.

### What remains outside the evidence

The release comparisons cover the scenarios in all five phases. They
leave broader validation work open. In particular, the receiver fixtures
supply some timing and tracking inputs directly. The gate checks correlate
queue and transmitter events without proving every gate state. The peer
checks use recorded bytes and a separate virtual CAN exchange. The six
ISO diagnostic standards remain unavailable for clause-level review.
The [compatibility table](../../COMPATIBILITY.md#automotive-ethernet)
lists the limits of the selected IEEE profile.

### Follow-up experiments

The [timing and transport guide](../../examples/automotive/timing-transport.md)
and [verification report](../../tests/reports/black-box/14/README.md)
cover both follow-ups. A dedicated timing link lets the zone lose and
regain synchronization while the wheel path remains available. A separate
J1939 transport application compares broadcast and addressed delivery
of the same record under competing brake traffic. The J1939 reference is
a Linux socket capture. A clause-level review still requires J1939-21.

## Original design

| Phase | Question the implementation should answer | Dependency |
| --- | --- | --- |
| [1. Collective perception](#1-collective-perception) | When can the car infer danger from a roadside observation? | Existing ITS-G5 and Salzburg models |
| [2. AUTOSAR end-to-end protection](#2-autosar-end-to-end-protection) | Can an actuator detect a bad command delivered in a valid frame? | Existing multi-event brake path |
| [3. Traffic signal priority](#3-traffic-signal-priority) | What happens when two ambulances request incompatible movements? | Existing intersection services and SUMO control |
| [4. SOME/IP and automotive Ethernet](#4-someip-and-automotive-ethernet) | Can a subscriber receive fresh data while a camera occupies the same link? | Existing SOME/IP and INET TSN models |
| [5. Diagnostics over IP and CAN](#5-diagnostics-over-ip-and-can) | Can a diagnostic transfer delay a brake command beyond its deadline? | Existing ISO-TP and CAN models, phase 4 for the shared Ethernet experiment |

Phases 1–3 can proceed independently. Phase 1 uses the single-command
crossing detector. Phase 2 needs the numbered snapshots of multi-event
braking. Joining those two paths would require a separate decision about
how a local crossing alarm expires. Phase 4 can start with ordinary
notifications and add phase 2 protection once both ends agree on the bytes.
Phase 5 can run a direct diagnostic exchange before the zonal network exists.

## 1. Collective perception

A vulnerable road user awareness message (VAM) describes its sender. A
Collective Perception Message (CPM) describes objects a sensor observed.
A decentralized environmental notification message (DENM) can carry the
roadside station's assessment of a hazard. That distinction determines
which station needs the crossing geometry and where processing time accrues.

```mermaid
flowchart LR
    Rider[Rider radio] -->|VAM| Car[Car predicts conflict]
    Sensor[Roadside sensor] -->|CPM| Car
    Sensor --> Road[Roadside unit predicts conflict]
    Road -->|DENM| Brake[Car requests braking]
    Car --> Brake
```

The [awareness example](../../examples/automotive/awareness/TrafficAwareness.ned)
already sends experimental reports on private port 60002.
[PerceptionService](../../src/rodas/applications/its/PerceptionService.ned)
reads mobility directly within a radius. Preserve it as a reproducible
baseline. Give the ETSI service its own codec, port and generation policy.

**Scope.** Use [ETSI TS 103 324 V2.1.1, Table 2, §§6–7 and Annexes A and F](https://www.etsi.org/deliver/etsi_ts/103300_103399/103324/02.01.01_60/ts_103324v020101p.pdf)
for a stationary roadside source on one channel. Use the port assignments in
[TS 103 248 V2.5.1, Table 1](https://www.etsi.org/deliver/etsi_ts/103200_103299/103248/02.05.01_60/ts_103248v020501p.pdf#page=8).
Retain the simulator's unsigned ITS-G5 profile. Defer moving sensors, fusion
of tracks from multiple sources and allocation across channels.

### Implementation sequence

1. **1A · Encode a roadside observation.** Add `CpmReport`, `CpmCodec` and
   packet inspection under [applications/its](../../src/rodas/applications/its/).
   Pin the [CPM schema](https://forge.etsi.org/rep/ITS/asn1/cpm_ts103324/-/raw/v2.1.1/asn/CPM-PDU-Descriptions.asn), the four other Annex A modules and
   [CDD V2.1.1](https://forge.etsi.org/rep/ITS/asn1/cdd_ts102894_2/-/raw/v2.1.1/ETSI-ITS-CDD.asn). Check version 2 and message ID 14.
   Follow the independent-vector approach of the
   [VAM generator](../../tests/protocol/itsg5/vam_vectors.py). First verify
   that the reference tool can encode the ASN.1 open types selected by
   container ID with unaligned Packed Encoding Rules (UPER).
   Require management data, one originating roadside unit container and
   one perceived object container in every CPM, even with no selected
   objects (§7.1.1). Include sensor information when due. Specify axes,
   units, confidence and unavailable values. Under the pinned CDD, a
   sample taken 40 ms before `referenceTime` has `measurementDeltaTime`
   of −40. Add the signed offset to the reference time at reception.
   Treat the saturated endpoints (−2048 and 2047) as bounds and exclude
   them from the crossing predictor, which needs an exact timestamp. Decode
   external vectors and check locally encoded bytes with an independent decoder.
   Reject truncation and malformed list lengths. Test a valid report with
   two objects in the local dynamic map and only one transmitted. Under
   §7.1.8.1, `numberOfPerceivedObjects` is two in that case. Use the
   encoded list length to decode the one entry.
2. **1B · Separate sensing from dissemination.** Feed `CpmService` timestamped
   tracks from a sensor adapter. Start with a fixed sensor and scripted
   observations. Add a SUMO adapter that samples one coherent traffic step.
   Timestamp the observation at that step and expose it to the service
   only after the configured sensing delay. At a generation event use
   only samples already available, even if a newer SUMO step exists.
   Check this with two samples separated by less than the delay.

   [SUMO vehicle positions](https://sumo.dlr.de/docs/TraCI/Change_Vehicle_State.html)
   refer to the front bumper. The CDD defines `PerceivedObject.position`
   at the centre of the bounding box. For the planar Salzburg model,
   subtract half the [configured length](../../showcases/wireless/itsg5/salzburg/pair.rou.xml)
   along the vehicle heading before encoding east/north offsets. For
   example, the rider's centre lies 0.975 m behind the front. Test a
   known centre against decoded bytes independently of the car's predictor.

   Randomly allocate available 16-bit object IDs on a dedicated seeded
   stream, retain each ID over the track's lifetime and enforce the reuse
   delay in §7.1.8.2. Use a fixed station identity. Keep the association
   with SUMO actors at the sensor and in the analysis only. Describe the
   fixed sensor by ID, type, east/north/up coverage and `shadowingApplies`
   (§7.1.6). Place an obstruction between car and rider while keeping
   the roadside view clear.
   In a separate run block the roadside view from the start. Treat each
   field of view as static. A future sensor with changing coverage must
   also implement the perception region updates in §6.1.2.2. Vary sensing
   delay and position error independently of radio propagation. No onboard
   camera is modelled here, so the car's blind spot is a scenario assumption.
3. **1C · Select objects and send CPMs.** Implement the generation timer,
   sensor refresh and object inclusion rules in §§6.1.1–6.1.2 with
   `ObjectInclusionConfig = 1`. Compute quality from detection history,
   confidence and track age (§7.1.8.6). With the Annex F threshold of
   three, exclude quality three and consider quality four. Select newly
   detected eligible objects of either type. Adopt the recommended group
   refresh of all eligible Type A objects when any Type A object, such
   as a cyclist, reaches half `T_GenCpmMax` since inclusion. For a car
   (Type B), compare with the last included sample. Position and speed
   changes must exceed their respective thresholds to trigger inclusion.
   A change in direction of travel triggers at equality, as does elapsed
   time at `T_GenCpmMax`. Exercise each trigger in isolation with optional
   early inclusion disabled.
   For a track that first failed the quality check and has no previous
   inclusion, use time since detection for refresh and skip motion
   comparisons until a sample has been sent. Record this as a RODAS choice.

   Start with the Annex F defaults of 100 ms minimum and 1 s maximum
   between generation events. Include sensor information in the first
   CPM and once at least 1 s has elapsed since its last inclusion.
   Distinguish a sensor refresh with an empty object list from a later
   event with nothing due, which produces no message. Select
   `MessageAssemblyConfig = 0` and order objects by §6.1.3.2 utility with
   a deterministic tie break. Budget the encoded bytes including segment
   metadata. For multiple CPMs use the schema field `segmentationInfo`
   (§7.1.3 calls it `messageSegmentInfo`). Retain the common reference
   time and map count in every segment, number segments from one, put due
   sensor information in the first and check each selected object appears
   once across the set. Test an exact fit, a split and the
   eight-message limit. Reject an unrepresentable set before submission,
   including a ninth segment or a local count above 255. Report these as
   limits of the selected simulation profile.
4. **1D · Deliver the observation to the car.** Bind Basic Transport Protocol
   (BTP-B) port 2009 in dedicated station variants. Match the order of
   [BTP gate pairs](../../src/rodas/transportlayer/btp/Btp.ned) to
   `localPorts`, including [Salzburg's VAM override](../../showcases/wireless/itsg5/salzburg/Salzburg.ned).
   Register the BTP-B port for dissection as in
   [ItsInfrastructureProtocol](../../src/rodas/applications/its/ItsInfrastructureProtocol.cc).
   Use GeoNetworking single-hop broadcast with an explicit traffic class
   and a lifetime at most 1 s. The [1,398-byte GeoNetworking limit](../../src/rodas/networklayer/geonetworking/GeoNetworking.h)
   leaves 1,394 bytes after the [four-byte BTP header](../../src/rodas/transportlayer/btp/BtpHeader.msg).
   Apply any tighter access-layer budget from §6.1.3.1.
   Distinguish assembly, submission and radio start. Keep the private port
   unchanged. Key tracks by sender and object ID. Accept distinct objects
   from sibling segments even if another segment is lost. Reconstruct
   measurement time. For this sensor profile, discard future measurements
   before recording the latest timestamp. Follow one with a valid fix for
   the same track and require delivery. Suppress duplicate and older samples
   and expire tracks before ID reuse. Leave the brake predictor's age limit
   to the application. Omission from one CPM does not mean a rider disappeared.
5. **1E · Reuse the crossing decision.** Extract the trajectory comparison
   from [VamCrossingDetector](../../src/rodas/applications/its/sumo/VamCrossingDetector.cc)
   into a function accepting an observation and the car's own state. Keep
   the VAM result unchanged. Convert east/north offsets about the roadside
   reference to scene coordinates. For the matched crossing comparison,
   include `objectDimensionX` and `angles.zAngle` with confidence. Recover
   the front from the received centre, length and orientation before
   comparing arrival times. Allow for length and angle quantization.
   Keep position-only objects in the map. For braking, require usable
   geometry, a rider classification and velocity with the applicable
   confidence fields. Convert polar velocity measured counterclockwise
   from east to heading clockwise from north. Test east and north
   separately. Use the measurement age once, including sensor delay.
   Apply the same lateral tolerance as in the VAM run.
   Feed `crossingRisk` to the existing single-command path.

### Acceptance experiment

Extend [Both had green](../../showcases/wireless/itsg5/salzburg/doc/index.rst)
with a simulated obstruction and a rider who sends no VAM. Preserve the
recorded encounter separately. Run the same initial conditions with no
warning, rider VAM, roadside CPM and roadside DENM. Enable a rider radio
only in the VAM run. For CPM alone, derive from
[Onboard](../../showcases/wireless/itsg5/salzburg/omnetpp.ini), keep the
roadside station and disable `detector.broadcast`. In the CPM network
variant, extend the fixed `monitorOnly = !parent.infrastructure` expression
so the ideal detector only records motion in this run. Point
`crossingDetectorModule` at a CPM detector independent of `vamEnabled`.
Require a received CPM and one command in a scripted conflict. Suppress
all CPM receptions in the paired run and require zero commands. In both
cases check that the roadside unit sent no DENM. In the blocked-sensor
run, require sensor refreshes but no rider track or brake command.

For the matched DENM comparison, adapt
[CrossingRiskDetector](../../src/rodas/applications/its/sumo/CrossingRiskDetector.cc)
to project the same timestamped car and rider observations onto the mapped
lanes using the same front reference. Only the ideal roadside reference
and evaluation trace read both lane positions directly.
The turning car may use its own position in every run. The comparison
includes differences in the prediction algorithms. To isolate transport,
measure submission-to-reception time separately on fixed traffic traces.

Measure observation age at the decision, bytes on air, first risk decision
and actuation time. Report the car front's signed distance to the crossing
(positive upstream) at two distinct SUMO samples. Use the first sample
where the rider's front reaches the crossing and the first where its rear
has passed it, as in the [Salzburg clearance check](../../showcases/wireless/itsg5/salzburg/check.py).
In the unchanged unwarned run the respective margins are about +1.08 m
at 2.65 s and −0.34 m at 2.95 s. Report missing decisions separately.

In two independent scripted runs hold delivery time fixed. Set the age
at the detector to its configured limit and then 1 ms above it, keeping
all other decision criteria satisfied. Require receipt in both runs,
a brake command at equality and an explicit stale rejection above the
limit. Include a packet capture and a timeline from sensor sample to
actuator. The obstruction and error distribution are study assumptions.

## 2. AUTOSAR end-to-end protection

A gateway can accidentally change a command before the outgoing link
calculates its frame checksum. The next controller then receives a valid
frame with the wrong command. Protecting the application bytes at the
source lets the receiver check what crossed the gateway.

```mermaid
flowchart LR
    ECU[Source adds E2E header] -->|CAN FD| G[Gateway changes one bit]
    G --> TX[FlexRay computes frame CRC]
    TX --> RX[Frame check passes]
    RX --> Check[Actuator detects E2E mismatch]
```

In this fault example the frame's cyclic redundancy check (CRC) covers
the changed bytes. The end-to-end (E2E) CRC still covers the original data.

[BrakeCommand](../../src/rodas/applications/automotive/vehicle/BrakeCommand.h)
already occupies eight bytes. [CanGateway](../../src/rodas/applications/automotive/gateway/CanGateway.cc)
accepts eight-byte Classical CAN base frames and checks the FlexRay slot
capacity. Use a separate, opt-in CAN FD route for protected snapshots.
This preserves the original application fields and the timing of legacy runs.

| Proposed use | Layout and ownership |
| --- | --- |
| Profile 1 on Classical CAN | Use a separate eight-byte compatibility fixture with `E2E_P01_DATAID_BOTH`, CRC in byte 0, counter in the low nibble of byte 1, high nibble zero and six data bytes. R24-11 §6.5 directs new designs to Profile 11. |
| Profile 5 on the brake route | Use CRC bytes 0–1, counter byte 2, snapshot bytes 3–10 and a reserved zero at byte 11. Compute the CRC over bytes 2–11 followed by the Data ID, low byte first. The Data ID stays off the wire. |
| Profile 4 for larger data | Use a separate telemetry example with length, counter, Data ID and CRC. Reuse it for a phase 4 event. |

The frame layouts are RODAS choices. Use the wire rules, state transitions
and worked vectors from [AUTOSAR Foundation R24-11 E2E Protocol, §§6.3, 6.5, 6.7, 6.8 and 6.20](https://www.autosar.org/fileadmin/standards/R24-11/FO/AUTOSAR_FO_PRS_E2EProtocol.pdf).
The Data ID identifies the protected data stream. The protection counter
and the application snapshot serial serve different purposes.

### Implementation sequence

1. **2A · Implement the profile functions.** Add `applications/automotive/e2e`
   with profile-specific protect and check functions, configuration validation
   and separate state per stream and receiver. Implement Profiles 1 and 5,
   then 4. Verify byte order, offsets, CRC inputs, initial values, wrap and
   allowed counter gaps against independent vectors. Reject unsupported
   lengths or overlapping fields during initialization.
2. **2B · Separate checking from actuator policy.** Report the profile result
   on each check, then update the configured E2E receiver state machine.
   Distinguish a received repeat from a check with no new data.
   [BrakeCanApp](../../src/rodas/applications/automotive/vehicle/BrakeCanApp.cc)
   sends on events, so silence alone cannot establish a lost command.
   Test missing updates on a separate periodic source with a defined check
   period. On the event path, use the snapshot's absolute expiry and
   check the effect of loss when a later counter arrives.
   Define startup, loss and recovery thresholds in the example. For
   Profile 5, check every received data slot, including continuous
   retransmissions. Map both `OK` and `OKSOMELOST` to `E2E_P_OK`
   (PRS_E2E_00920). As a RODAS policy, pass a snapshot to the application
   only for that result and a resulting state of `E2E_SM_VALID`. Otherwise
   leave the last accepted command and its expiry unchanged. Exercise a
   long run of repeated slots and recovery with consecutive fresh updates.
   A repeated copy must never restart braking or extend validity. Keep
   [BrakeActuator's application checks](../../src/rodas/applications/automotive/vehicle/BrakeActuator.cc)
   after successful protection checks.
3. **2C · Carry the protected bytes intact.** Extend the multi-event
   [BrakeCanApp](../../src/rodas/applications/automotive/vehicle/BrakeCanApp.cc)
   and its [NED payload settings](../../src/rodas/applications/automotive/vehicle/BrakeNetwork.ned).
   Derive a configuration from [Domain](../../examples/automotive/platform/omnetpp.ini).
   Make the fixed payload length conditional on protection. Configure CAN FD
   base format, 12-byte payload and compatible controllers. Extend the
   [route schema](../../src/rodas/applications/automotive/gateway/CanGateway.ned)
   with explicit eight-byte plain and 12-byte protected CAN FD options.
   Select one format per run for ID `0x100`, slot 3, channel A.
   Disable the default Ethernet copy in all matched runs. Its
   [monitor](../../src/rodas/applications/automotive/gateway/GatewayPayloadVerifier.cc)
   expects padding after the first eight bytes even when `expectedByte = -1`.
   Validate format, size and slot capacity per gateway route. Capture the
   complete payload at CAN delivery, gateway ingress and forwarding. The
   intervening [processor](../../src/rodas/applications/automotive/gateway/AutomotiveEcu.cc)
   logs at most eight bytes. Read the serial at byte 3 for protected
   commands and byte 0 for plain commands. For the protected route keep the
   [continuous static slot](../../examples/automotive/gateway/schedule.xml).
   The [cluster defaults](../../src/rodas/linklayer/flexray/FlexRayClusterConfiguration.cc)
   allocate eight words and the [controller](../../src/rodas/linklayer/flexray/FlexRayController.cc)
   pads the 12-byte write to 16 bytes. Require at least six static words
   at configuration time and exactly 12 bytes at CAN ingress. At reception
   validate the configured static length, exclude FlexRay padding, check
   the first 12 bytes including the reserved zero and pass
   only bytes 3–10 to the brake decoder. Reject undersized routes before
   the controller can truncate a write. Keep dynamic slots and the
   [eight-byte platform adapters](../../src/rodas/applications/automotive/vehicle/PlatformAdapters.cc)
   outside this example. Increment the protection counter once per new
   snapshot at the source. Retransmit protected bytes unchanged.
4. **2D · Inject faults between the links.** Add a scenario component that
   changes one deceleration bit, repeats a previous unit, drops an update
   or swaps two units after CAN reception and before FlexRay transmission.
   Schedule distinct slot opportunities for both swapped writes so the
   second cannot simply overwrite the first. Run one fault at a time.
   With `MaxDeltaCounter = 2`, drop one counter between fresh copies
   and expect `OKSOMELOST` on the next new copy. Swap adjacent updates
   and expect `WRONGSEQUENCE` on the backward step. Check that a receiver
   Data ID mismatch fails protection.

   Exercise expiry with a scripted actuator input so the timestamp can
   fall exactly on a millisecond boundary. Start in `E2E_SM_VALID` with
   a command generated at 800 ms and active until 1,500 ms. At 1,000 ms
   deliver the next counter
   and serial, generated at 900 ms with 100 ms validity and nonzero
   deceleration. Require a successful check, the actuator's `expired`
   disposition and immediate release. In a paired run corrupt the same
   unit and require the previous command to remain active until 1,500 ms.
   Send no further updates and keep mobility live through both deadlines.

### Acceptance experiment

Keep the original Domain run as a regression check. Its
[single warning](../../examples/automotive/connected/omnetpp.ini) cannot
exercise recovery. Use a scripted sequence of fresh DENM updates in the
new runs. Schedule fresh startup and recovery updates in consecutive
slots so repeats cannot displace them from the receiver's check window.
Match generation time and serial at the source, gateway ingress,
buffer write and slot assembly. This separates loss from replacement
before the slot. Compare protection enabled and bypassed at the receiver
with identical 12-byte inputs and faults. The bypass still extracts bytes
3–10 and applies the same application checks. End startup by cancelling
the last active warning. Verify both paths accept the release and the
car is moving before injecting the fault under a new warning ID.
Change the low bit of byte 10 in a new, unexpired command with the
default deceleration of
4.5 m/s². The changed command requests 4.4 m/s². Confirm
that the bypass accepts 4.4 and that the protected path accepts the link
frame but rejects the command. Require a CRC error on the protected
path. Also send an intact copy in a separate run from the same initial
state and require acceptance of 4.5, ruling out startup or expiry as
the reason for rejection. Follow with fresh commands through recovery.
Trace the profile status, receiver state, application decision, original
expiry and first speed change. Distinguish repeated slots from new commands.
For the incremental cost of the four bytes, compare fault-free eight-byte
and 12-byte CAN FD runs with the same rates, slot schedule and routing.
Measure actual CAN airtime including stuffing. Static FlexRay frames
remain the same size. A Classical CAN comparison also changes the frame
format.

## 3. Traffic signal priority

[CorridorPriorityApp](../../src/rodas/applications/its/sumo/CorridorPriorityApp.cc)
treats a fresh Cooperative Awareness Message (CAM) from one configured
vehicle approaching along the corridor as a reason to start clearance
when the configured program and phase allow it. Keep that experiment. Add an
explicit Signal Request Extended Message (SREM) from each ambulance and a
Signal Status Extended Message (SSEM) from the intersection. A grant tells
the ambulance how the controller handled its request. The traffic signal
can still be red during clearance.

Use [ETSI TS 103 301 V2.3.1, §8, Table 18 and Annex A](https://www.etsi.org/deliver/etsi_ts/103300_103399/103301/02.03.01_60/ts_103301v020301p.pdf#page=27).
Start with direct, single-hop broadcast within range, one intersection per
request and the existing unsigned radio model. The scenario assigns vehicle
roles. Table 18 requires integrity, non-repudiation and source authentication.
The unsigned experiment cannot establish those properties.

```mermaid
sequenceDiagram
    participant A as Ambulance A
    participant B as Ambulance B
    participant R as Roadside controller
    participant S as SUMO
    A->>R: SREM for eastbound movement
    B->>R: SREM for side-road movement
    R-->>A: SSEM lists A processing and B rejected
    R-->>B: Same broadcast
    R->>S: Queue transition to clearance
    alt Request still valid and phase matches
        S-->>R: Phase command submitted
        S-->>R: Snapshot confirms intervention active
        R-->>A: SSEM granted A
        S-->>R: Later snapshot shows eastbound green
        R-->>A: SPATEM reports movement state
    else Request became stale
        S-->>R: Command discarded
        R-->>A: SSEM rejected A
    end
```

The first two reply arrows show reception of one broadcast. The example
assumes A wins and the controller must change phase. The grant follows
confirmation that intervention is active. The later green comes from SUMO.
If the queued command becomes stale, this example rejects A after
rechecking the current state.

### Implementation sequence

1. **3A · Add the messages.** Build `SremCodec`, `SsemCodec` and facilities
   services alongside [MAPEM and SPATEM](../../src/rodas/applications/its/ItsInfrastructureProtocol.h).
   Register and bind BTP-B ports 2007 and 2008 in matching gate order.
   Generate independent vectors from the [SREM](https://forge.etsi.org/rep/ITS/asn1/is_ts103301/-/raw/release2_v2.3.1/SREM-PDU-Descriptions.asn) and [SSEM](https://forge.etsi.org/rep/ITS/asn1/is_ts103301/-/raw/release2_v2.3.1/SSEM-PDU-Descriptions.asn) modules and
   the release's DSRC modules with CDD V2.4.1. Keep this CDD separate
   from the CPM dependency. Check version 2 and message IDs 9 and 10
   respectively, including wrong combinations of port and ID. Include requestor,
   intersection, inbound and outbound lanes, request ID, sequence, timing
   and status. Require `srm.sequenceNumber` and the optional `requester`
   in each status entry for correlation. Decode both ambulances' statuses
   and verify that an unrelated status cannot grant local priority.
2. **3B · Track the request at both ends.** Use received intersection geometry
   (MAPEM) to resolve the requested movement. Let the vehicle create, repeat,
   update, cancel and expire a request. Correlate by intersection, requester
   and request ID. Accept a reply only from the configured controller
   for that intersection. Match the echoed sequence in `SignalRequesterInfo`
   to the outstanding version. With fixed identities, maintain a seven-bit
   `MsgCount` per sender and message type. Increment it on changed
   content, including an update or cancellation. Repeat identical bytes
   within 10 s with the same count. An unchanged repeat must neither
   extend validity nor queue a second transition. Track the intersection's
   `SignalStatus.sequenceNumber` separately. Ignore a delayed `processing`
   after a newer decision for the same request. Bound the reordering
   window to fewer than 64 changes for modular comparisons. Test
   distinct requesters reusing the same eight-bit request ID,
   127-to-0 sequence wrap, a late update after cancellation and responses
   for an older version or another intersection. Bound request lifetimes
   and retain cancelled IDs through the late-packet window. Withhold every
   copy of the final status to test loss. The vehicle cannot infer a grant
   from its own transmission or a green light.
3. **3C · Arbitrate conflicting movements.** Collect eligible requests at a
   defined controller tick. For the first experiment prefer the earliest
   estimated arrival reported in the request, breaking ties by station ID.
   Require arrival and duration for new requests and updates. Use the
   package's minute and second for arrival and expire at arrival plus
   duration. Keep the message timestamp separate. With the existing
   [100 ms traffic step](../../showcases/wireless/itsg5/sumo/priority.sumocfg),
   schedule decisions every 10 ms starting at 5 ms to avoid simultaneous
   decisions and snapshots. Use a common time origin and send the initial
   status at the decision without waiting for SUMO. Include only
   requests received strictly before the tick that are still valid at
   the tick. Reject the conflicting request for that version. Retain one
   pending winner per light and re-evaluate it with new contenders until
   submission. Send a revised status if the decision changes. Make this
   policy explicit and independent of the codec. For a red approach,
   validate the program, conflicting movements and minimum green. Queue
   a transition only from the opposing green to its configured yellow.
   Let SUMO run the clearance intervals. Defer a decision to change phase
   while minimum green or clearance is in progress. Check that the
   projected green overlaps the requested service window. Defer if the
   green would end before or at arrival, and reject if even the earliest
   possible green would start at or after expiry.
   Also cover a winning approach that already has green. If the remaining
   green covers the request, record service without intervention, decline
   the extra priority (`rejected`) and send no phase command. Otherwise
   keep the request pending for reassessment until it expires. Do not
   restart the active phase to extend it.
4. **3D · Report the actual outcome.** The
   [SUMO manager](../../src/rodas/mobility/sumo/SumoScenarioManager.cc)
   submits commands only at a later snapshot and can discard stale or
   additional changes for the same light. Give each new phase request a
   correlation ID and emit its submission or discard outcome. Invalidate
   queued work immediately on cancellation, replacement of the winner
   or receipt of a newer version, even between the last decision tick
   and the next traffic step.
   The manager emits `stepCompleted` before submitting work queued strictly
   before that snapshot. Discard a request at or beyond its expiry.
   Preserve existing callers. Require both a matching submission and a
   later snapshot in the expected program and clearance phase before
   reporting `granted`. A natural transition after a discarded command
   must never produce a grant. Check that the request is still current.
   If confirmation fails, re-evaluate and report the outcome. Once
   clearance starts, finish it even if the request is withdrawn. Limit
   the grant until the resulting green ends or the request expires,
   whichever comes first. Reject conflicting requests while the grant
   is active. Track submission and observed green separately.
5. **3E · Publish defensible timing.** Add a controlled mode to
   [SumoIntersectionStateProvider](../../src/rodas/applications/its/sumo/SumoIntersectionStateProvider.cc).
   Publish the observed movement in the signal phase and timing message
   (SPATEM). Select status bits for the actual operating mode. If an
   intervention can shorten the phase, omit the optional timing block
   until the controller can guarantee an earliest end. Verify the phase
   remains observable while speed advice based on the old bound ends. Preserve
   fixed-time publication elsewhere. Check how
   [IntersectionObservationApp](../../src/rodas/applications/its/sumo/IntersectionObservationApp.ned)
   handles unavailable timing and mismatched map revisions. In a separate
   scripted run, enable `observeVehicleLanes` and `speedAdviceEnabled`
   for an ordinary approach with `perfectTiming` disabled. Establish an
   active speed cap on red, then deliver a fresh red observation without
   timing. Require withdrawal of the cap while red remains visible.

### Acceptance experiment

Replay the [two-signal corridor](../../showcases/wireless/itsg5/sumo/ItsG5Priority.ned)
with fixed signals, CAM-based control and explicit requests. Disable the
CAM controller for explicit requests. The existing [MAPEM service](../../src/rodas/applications/its/MapemService.cc)
repeats one cached topology. Give each light its own roadside station,
map publisher and controller in the new configuration. Configure distinct
station and intersection IDs. Enable the vehicle's map and phase services
and keep one observation context per source and intersection. Request
each movement only after receiving its map. Drop one map stream and verify
that it blocks only the corresponding request.

Add a second ambulance on [sideRoad1](../../showcases/wireless/itsg5/sumo/priority.rou.xml).
Keep the existing cross traffic. A departure at 0 s, lane position 10 m
and speed 6 m/s puts the second ambulance behind `ordinary1`. Give the
ambulances fixed, distinct station IDs. Keep 501 for the eastbound
ambulance that triggers the existing CAM policy. Deliver both requests
in one decision interval while both vehicles are upstream. Reverse packet
order with identical contents and require the same winner. Include a tie
on arrival time to exercise the station ID rule.

In [program 0](../../showcases/wireless/itsg5/sumo/priority.net.xml) the first
character controls `southIn1 → northOut1` (link 0). Despite the edge
names, SUMO reports heading 180° on this approach. The second character
controls `westIn → middle` (link 1). For an eastbound intervention verify
`Gr → yr → rG`. Separately start in phase 2 with only the side-road
request and verify `rG → ry → Gr`. Exclude simultaneous greens.
Measure the two-second yellow between the first snapshots showing
yellow and the following green.
For example, in SUMO 1.25.0 a phase 1 command at 1.0 s gives a first
yellow snapshot at 1.1 s and a first eastbound green snapshot at 3.1 s.
SUMO's `getNextSwitch()` returns 3.0 s during yellow. Use snapshot times for the
observed duration and the command time for submission latency. Test
cancellation just before submission, a natural switch before submission
and a lost status response in separate runs.

Check the [Table 18](https://www.etsi.org/deliver/etsi_ts/103300_103399/103301/02.03.01_60/ts_103301v020301p.pdf#page=30)
response target of less than 100 ms. For the study,
measure first SREM submission to first matching SSEM reception for that
version. A retry does not reset the clock. Separate late and absent
responses. Also report the time to a final decision, since an initial
`processing` reply can precede the grant by several traffic steps.
Plot request, decision, submission if any, first observed green at or
after the request and stop-line passage for each ambulance. Record an
already-green approach explicitly. Report cross-traffic waiting time
and unserved requests alongside the winner's travel time. Keep departure
schedules and traffic demand fixed across policies. Extend the original 15 s run through
clearance and passage or report vehicles still waiting at the cutoff.

## 4. SOME/IP and automotive Ethernet

A controller discovers a wheel-speed service and subscribes to updates.
A camera then starts sending bursts through the same switch. When a wheel
sample gets old, did the subscription lapse, did the provider skip a
publication, or did the sample wait behind a camera frame?

Build the service exchange and the switched network independently. Join
them after each has a deterministic example. [SomeIpApp](../../src/rodas/applications/someip/SomeIpApp.ned)
currently discovers an IPv4/UDP endpoint and calls a 32-bit echo method.
The [vehicle platform](../../examples/automotive/platform/VehiclePlatform.ned)
uses dedicated Ethernet links and application replication. Preserve both
as controls.

```mermaid
flowchart LR
    Edge[Wheel-speed provider] -->|SOME/IP events| SW[Zone switch]
    Camera[Camera and radar] -->|Bursts| SW
    SW -->|Shared egress| Core[Backbone switch]
    Core -->|Wheel speed| Client[Central subscriber]
    Client -->|Command| Core
    Core -->|Command| Act[Ethernet actuator]
```

Start with this single path. The shared egress is where time-sensitive
networking (TSN) can reserve transmission windows for control traffic.

### Implementation sequence

1. **4A · Generalize the wire codec.** Use one release for the new work,
   [AUTOSAR R22-11 SOME/IP](https://www.autosar.org/fileadmin/standards/R22-11/FO/AUTOSAR_PRS_SOMEIPProtocol.pdf)
   and [SOME/IP Service Discovery](https://www.autosar.org/fileadmin/standards/R22-11/FO/AUTOSAR_PRS_SOMEIPServiceDiscoveryProtocol.pdf).
   Compare the affected requirements with the [existing mixed-edition vectors](../../tests/protocol/someip/discovery.md).
   Split the fixed shapes in [SomeIpMessage](../../src/rodas/applications/someip/SomeIpMessage.h)
   into a common header, payload and bounded discovery entry and option
   lists. Check lengths, endpoint references and message types before
   changing state. Keep the original Find, Offer, request and response bytes.
2. **4B · Deliver events over UDP.** Add an event group containing a
   periodic wheel-speed event with a sample ID, source time and speed.
   Treat it as a pure event. A subscription acknowledgement must not
   trigger an initial value. Have the client omit the request for one
   (PRS_SOMEIPSD_00465 and PRS_SOMEIPSD_00811). Schedule
   the next publication distinctly later to make this observable.
   Implement SubscribeEventgroup, positive and negative acknowledgements,
   renewal, stop, expiry and notification. Use unicast for subscription
   control even with multicast data (PRS_SOMEIPSD_00472). With finite
   lifetimes, have interested clients subscribe on each cyclic Offer
   (PRS_SOMEIPSD_00449). Track service availability separately from
   each subscriber's endpoint and expiry. Begin
   with unicast delivery, then add multicast notification with explicit group
   membership and the advertised multicast endpoint. Distinguish multicast
   discovery from multicast data. Exercise a provider restart before the
   old Offer expires. Check reboot detection against separate unicast
   and multicast session histories (PRS_SOMEIPSD_00258), then require
   renewed subscription and delivery.
3. **4C · Carry larger payloads.** Add TCP endpoints with stream framing
   across partial reads and multiple messages per read. Separately implement
   SOME/IP-TP segmentation over UDP. Bound reassembly memory and lifetime.
   Following PRS_SOMEIP_00733–00754, send non-overlapping segments in
   ascending order with equally sized nonfinal payloads aligned to 16 bytes.
   Use a scripted sender to test reception in ascending and descending
   order, cancellation on a detected gap, and duplicates and overlaps
   with the last received bytes taking precedence. If supporting the
   optional cancellation on conflicting bytes, test that mode separately
   (PRS_SOMEIP_00753). Match the configured message ID, versions and
   message type with the TP flag masked. Separate concurrent senders by
   IP address, port and client ID. Start a new assembly on a changed
   session in the same buffer. Verify coverage of every byte, restore the
   original length, use the return code of the last segment used and
   clear the TP flag before delivering once.

   For a protected event, apply Profile 4 before segmentation and check it
   after reassembly. Start the protected range at Request ID, byte 8 of
   the original message. A 64-bit offset places the 12-byte E2E header
   immediately after Return Code (PRS_SOMEIP_00941 and R24-11 E2E §6.7.3,
   Table 6.22). With 3,000 telemetry bytes, the protected length is 3,020
   bytes, within the 4,096-byte limit. Split the 3,012 payload bytes into
   1,392, 1,392 and 228 bytes. Exclude the per-segment TP headers from
   protection. Verify this cross-release choice with independent bytes
   and reject a complete assembly with one altered telemetry byte.
4. **4D · Map the automotive Ethernet profile.** Use the indexed
   [IEEE 802.1DG-2025](https://1.ieee802.org/publication-ieee-802-1dg-2025/)
   (`ieee8021dg-2025`), Clause 5 and Annex A. Select station requirements
   for each end station and bridge. Record each applicable clause, role,
   INET parameter, observable check and unsupported behavior in the
   [compatibility notes](../../COMPATIBILITY.md). Keep configurations
   experimental until the selected requirements have been verified.

   For the optional capabilities in §5.9 (SR-D), use IEEE 802.1Q-2022
   §8.6.8.4 for bridge transmission gates and IEEE 802.1DC-2024 §7.2.4
   for end stations. Use 802.1DG Clause 8 for configuration guidance.
   Choose IEEE 802.1AS-2020 for synchronization from the alternatives
   in D.5. Document which corrections and amendments the model covers.
   Distinguish stream identification (802.1CB-2017 Clause 6, plus
   802.1CBdb-2021 where applicable) from frame replication and elimination
   for reliability. Keep the latter a separate experiment outside the
   automotive profile (802.1DG C.9 and Annex F).
5. **4E · Build the zonal example.** Use INET's `TsnDevice` and `TsnSwitch`
   following the [Ethernet guide](../../doc/src/users-guide/ch-automotive-ethernet.rst).
   Connect CAN and LIN edge traffic, a camera and radar source, central
   compute and an actuator. Specify frame sizes, bursts, link rates, VLAN
   priorities, queues, deadlines and clock sources in a stream table.
   Route competing streams through a common egress port. Have the central
   subscriber emit one command per accepted sample and carry its sample ID
   to the actuator. Use a configured processing delay. Start with one
   path and ordinary queues. Add time synchronization and scheduled gates,
   then two link-disjoint paths between the zone and backbone switches.
   Assign a sequence number to each wheel-speed frame before splitting
   it at the zone switch. Preserve that number on both paths and map both
   incoming streams to one recovery history at the backbone. Size INET's
   `StreamMerger` history to retain each number until its slower copy
   arrives. Keep multicast subscription tests separate.
   Disable application duplication for the network redundancy comparison.
   Verify each mechanism against the selected INET build before combining
   them. Keep experimental variants distinct from profile requirements.

### Acceptance experiment

Run the [echo controls](../../examples/automotive/someip/README.md), then
subscribe two clients to the same event. Keep cyclic Offers reaching
both clients. Drop every renewal and retry from one client until its
subscription expires at the provider. Verify expiry from the last
accepted Subscribe and its lifetime. In unicast mode, require no new
sends to the expired endpoint, allowing for packets already in flight.
Set `MULTICAST_THRESHOLD` to 0 with unicast client endpoints for that
run and to 1 for server multicast even with one remaining subscriber
(PRS_SOMEIPSD_00851). Observe group transmission, membership
and application acceptance separately. A shared
packet capture alone cannot establish subscription state. Check the first
new sample after restoring the blocked client's subscription and continued
delivery to the other client. Separately drop the first renewal
acknowledgement. Verify that the provider extended the subscription
and that the client retries after the configured delay. Then suppress
all acknowledgements through a finite retry limit and check that retries
stop. Place the next cyclic Offer after this observation window so a
new subscription cannot be mistaken for a retry (PRS_SOMEIPSD_00808).

For the zonal experiment, hold traffic releases fixed and vary one condition
at a time. Give the camera and wheel-speed queues adjacent, non-overlapping
windows. With an ideal clock, preemption off and the egress idle, queue
the wheel sample before its window opens. Compute the camera frame's
gate duration as `(dataLength + extraLength) / bitrate + extraDuration`
using INET's `PeriodicGate`. Set the overhead to include any bytes added
downstream and account for the interframe gap once. Verify against the
time when the MAC can start the next frame.

Let the camera frame reach the gate exactly that duration before closure.
Repeat one representable clock tick later. With the implicit guard band
enabled, require admission at equality and deferral in the later run.
Disable it for the same late arrival. Check that the camera starts and
delays wheel transmission relative to the guarded run. In separate runs,
offset the clock driving the gates and interrupt one redundant link.
Cut the link between samples after all earlier copies have drained.
Verify two arrivals per sample at the elimination point before the cut
and one afterwards. Require exactly one frame leaving the merger and
one application delivery per sample in both intervals
with the surviving path uncongested. Capture queue entry, actual gate
state, transmit start, duplicate elimination and application delivery.
A gate opening cannot interrupt a frame already on the wire without
preemption.

Measure elapsed time from sample creation to subscriber acceptance and
to actuator use separately in simulation time. Report local timestamp
error separately when offsetting a clock. Record application duplicates
and link utilization. For each intended subscriber during a fixed active interval,
classify each generated sample as on time, late or missing. Count delivery
at the deadline as on time. Count late and missing samples as deadline
misses and allow time for outstanding deliveries at the end.
Keep intentional subscription outages separate. Include the unshaped
case and a gate schedule that misses the target. An observed
maximum describes those runs only. A deterministic bound requires a separate
analysis of the traffic and schedule.

## 5. Diagnostics over IP and CAN

A workshop tester reads a record from an electronic control unit (ECU).
The vehicle gateway acknowledges the diagnostic message on Ethernet.
The requested value still has to cross the CAN bus. Measure those two
events separately so a fast acknowledgement cannot conceal a slow or
failed read.

[UdsReadDataApp](../../src/rodas/applications/canapp/UdsReadDataApp.cc)
currently requests one data identifier (DID) and returns one configured
byte over ISO-TP, the CAN transport protocol. Preserve the existing
[read example](../../examples/automotive/signals/protocol-profiles.md).
Share the new Unified Diagnostic Services (UDS) logic between IP and CAN
endpoints. A separate gateway for diagnostic communication over Internet
Protocol (DoIP) will route complete diagnostic messages. The existing
one-way CAN frame gateway has different addressing and payload constraints.

```mermaid
sequenceDiagram
    participant T as Workshop tester
    participant G as DoIP gateway
    participant E as CAN ECU
    T->>G: Discover vehicle over UDP
    G-->>T: Vehicle identification
    T->>G: Open TCP and request routing activation
    G-->>T: Activation response
    T->>G: ReadDataByIdentifier
    G->>G: Local router accepts the complete UDS request
    G-->>T: DoIP acknowledgement
    G->>E: UDS request over ISO-TP
    E-->>G: First Frame
    G->>E: Flow Control
    E-->>G: Consecutive Frames
    G-->>T: Reassembled UDS response over DoIP
```

This example shows a successful multi-frame read with one Flow Control
frame permitting the whole response. The diagram shows one possible
ordering. Measure acknowledgement and forwarding independently.

### Evidence for the diagnostic model

Implement a limited diagnostic profile using the public AUTOSAR Classic
Platform R24-11 specifications. Map their observable behavior to RODAS
events. For example, the gateway's local routing interface can report
that it accepted all request bytes. That event permits a positive DoIP
acknowledgement even if the subsequent CAN transfer fails. RODAS can
model this distinction without implementing the AUTOSAR software stack.

| Source and local document ID | Behavior to check |
|---|---|
| [Diagnostic Communication Manager](https://www.autosar.org/fileadmin/standards/R24-11/CP/AUTOSAR_CP_SWS_DiagnosticCommunicationManager.pdf) · `autosar-dcm-r24-11` | Server timing and session expiry in §§7.2.4.6 and 7.2.4.13–14. Session control, reads and TesterPresent in §§7.4.2.2, 7.4.2.6 and 7.4.2.16. |
| [Diagnostic over IP](https://www.autosar.org/fileadmin/standards/R24-11/CP/AUTOSAR_CP_SWS_DiagnosticOverIP.pdf) · `autosar-doip-r24-11` | Header, discovery, activation and diagnostic exchange in §§7.3.1, 7.3.2.2–3 and 7.3.2.6. TCP reception in §7.5.1. |
| [CAN Transport Layer](https://www.autosar.org/fileadmin/standards/R24-11/CP/AUTOSAR_CP_SWS_CANTransportLayer.pdf) · `autosar-cantp-r24-11` | Transmission confirmation, reception, segmentation and flow control in §§7.2.1–2 and 7.3.1–2. |

Use the [test claim categories](../../tests/quality/README.md) for each
observable result. Record the stimulus, configuration, source, expected
bytes or timing boundary and failure condition. A **supported** claim
needs a direct check of a specific AUTOSAR requirement under its stated
conditions. Classify agreement with a versioned peer, a published example
or a RODAS modeling choice as **regression** evidence. Keep a claim
**unresolved** when the rule is delegated to unavailable ISO text. If
the evidence cannot distinguish the claimed outcome, narrow the claim
or mark it **weak**. Test scenario assumptions separately.

Reserve ISO conformance assessment for a later review of
[13400-2:2025](https://www.iso.org/standard/13400-2),
[14229-1:2026](https://www.iso.org/standard/87962.html),
[14229-2:2021](https://www.iso.org/standard/77322.html),
[14229-3:2022](https://www.iso.org/standard/77323.html),
[14229-5:2022](https://www.iso.org/standard/76882.html) and
[15765-2:2024](https://www.iso.org/standard/84211.html).
Check dated references before transferring any expectation between
editions. For example, the R24-11 DoIP specification cites ISO 13400-2:2019,
and the Diagnostic Communication Manager describes a mix of 2013 and 2020
UDS behavior on page 33. Keep the [extended addressing and padding
questions](../../tests/STATUS.md#open-claims) open. Use normal addressing
and record the padding settings for these experiments.

### Implementation sequence

1. **5A · Model a diagnostic transaction.** Add a transport-independent
   core for `UdsClient` and `UdsServer` in `applications/automotive/diagnostics`.
   Support ReadDataByIdentifier, DiagnosticSessionControl and TesterPresent.
   Read one DID per request, with short and long values in separate cases.
   Enable reads in the default and extended sessions. Restrict one DID
   to the extended session. With other access checks satisfied, require
   negative response code `0x31` for an unknown DID or a DID unavailable
   in the current session (`SWS_Dcm_00438` and `SWS_Dcm_00434`). Define session
   inactivity, initial response deadline (P2), extended wait after a pending
   response (P2*) and client transport allowances. Document timer start and
   stop events at each endpoint. Distinguish response start from completion
   of a long transfer. Keep the ECU session timer separate from connection
   inactivity. For a slow read, schedule response pending (`0x78`) at
   the applicable server deadline minus its configured adjustment
   (`SWS_Dcm_00024`). Check the return to the default session on expiry
   (`SWS_Dcm_01670`). Record assumptions about the inactivity timer's
   start and stop events where `SWS_Dcm_01668` refers to ISO 14229-2.
   Exercise positive, negative, pending then final, timeout and
   late responses. Show a session-specific read succeeding after a session
   change, surviving a TesterPresent refresh and failing after inactivity.
   Reproduce the legacy one-byte exchange before adding IP.
2. **5B · Connect the tester to an IP ECU.** Use INET UDP for discovery and
   TCP for routing activation, diagnostic messages, acknowledgements and
   connection management. Enable the 2019 option and configure version
   `0x03` for both peers and the advertised version (`SWS_DoIP_00322`
   and `SWS_DoIP_00333`). Also accept a vehicle identification request
   with version and inverse `0xFF/0x00` and reply with the advertised
   version (`SWS_DoIP_00015` and `SWS_DoIP_00325`). Check the version
   pair first. For messages eligible for processing, validate payload
   type and length before allocating a payload buffer. Test split headers,
   consecutive messages in a single read, inactivity and reconnect.
   Before routing activation, silently discard
   a diagnostic message with valid version fields and use its length to
   locate the next header (`SWS_DoIP_00331`). Repeat with an incorrect
   inverse version. Require a generic header negative acknowledgement
   with code `0x00` and TCP closure even before activation
   (`SWS_DoIP_00330` and `SWS_DoIP_00014`). On an active connection
   with a valid tester address, check the diagnostic negative acknowledgement
   code for a target outside the tester's configured routes (`0x03`,
   `SWS_DoIP_00124`) and a mapped target excluded from the current activation
   (`0x06`, `SWS_DoIP_00127`). Verify that neither reaches the ECU.
   Forward only the UDS bytes and acknowledge after the local router
   accepts them all (`SWS_DoIP_00128` and `SWS_DoIP_00129`). Inject a
   local start-of-reception refusal equivalent to `BUFREQ_E_NOT_OK`.
   Expect diagnostic negative acknowledgement `0x08`, no ECU delivery
   and successful parsing of the next message (`SWS_DoIP_00216`).
   Start with one simulated tester and an unsecured, physically addressed
   exchange. Defer secure transport and functional broadcast addressing.
3. **5C · Bridge one CAN ECU.** Map the target logical address to an interface
   and a transmit/receive CAN ID pair. Connect the gateway's IP application
   and CAN transport adapter with a local request/response interface. Pass
   complete UDS bytes through the existing
   [IsoTp](../../src/rodas/transportlayer/isotp/IsoTp.ned) module
   on a [CAN node](../../src/rodas/node/can/CanNode.ned). Keep service
   execution at the ECU. Start with one outstanding transaction per route.
   Distinguish routing refusal, transport failure, negative UDS response and
   client timeout. [IsoTp.cc](../../src/rodas/transportlayer/isotp/IsoTp.cc)
   currently delivers completed data, emits a numeric error signal and
   resets transmit state on submission of a single or final frame.
   Preserve the existing CAN confirmation handling for First Frames and
   Flow Control. Expose reception start, completion and failures to the
   upper layer with direction and route. At zero separation time,
   `sendNextCf()` can submit another Consecutive Frame before the previous
   confirmation arrives. In the diagnostic profile, allow one unconfirmed
   data frame per sender on this route. Match confirmations by packet
   tree ID and apply the local transmission timeout (`N_As`) to each
   frame. Test a delayed confirmation and a missing one for a Single
   Frame and for intermediate and final Consecutive Frames. Require one
   upper-layer result, success only after the last confirmation
   (`SWS_CanTp_00090`) or failure on timeout (`SWS_CanTp_00310`).
   On timeout abort the session and keep the affected network protocol
   data unit unavailable for reuse until confirmation (`SWS_CanTp_00075`).
   Verify that a late confirmation releases it without reporting a second
   result. Keep observation signals separate from the gateway's protocol
   interface.

   Forward pending and final responses unchanged (`SWS_DoIP_00173`).
   As a RODAS policy, retain the association on a matching UDS pending
   response until a final reply, gateway timeout or disconnect. For a
   read, test the full pending response `7F 22 78` against a positive
   response ending in data byte `78`. Only the former extends the wait.
   Budget the gateway timeout for pending
   replies and full CAN reassembly. A DoIP acknowledgement never completes
   the read. The gateway cannot observe a tester's local timeout directly.
   Have the tester close TCP on timeout and reject late replies locally.
   Discard a response if the original socket has closed (`SWS_DoIP_00130`).
   After an ambiguous failure or disconnect, quarantine the route. A
   late CAN confirmation cannot by itself clear the risk of a late UDS
   reply. Drain the outstanding exchange or hold the route through a documented maximum
   reply lifetime including queueing and transport delays. If no such
   bound is available, isolate the route until the simulated ECU and
   transport have reset and queued or in-flight traffic has drained.
   An internal trace ID cannot distinguish identical replies on the CAN wire.
4. **5D · Exercise both shared links.** Add a tester and gateway to the
   phase 4 topology. Put the tester on the backbone and the gateway at
   the zone switch so replies compete with wheel-speed events in the same
   direction. For this variant, send the central command back through the
   switch pair to a zone controller. It transmits the command on the same
   Classical CAN bus as the diagnostic ECU. Use a CAN actuator in place of
   the direct Ethernet sink. Carry the sample ID through the controller
   and measure the deadline from wheel sampling to CAN actuator acceptance.
   Use a separate brake command of at most eight bytes and distinct
   11-bit CAN identifiers for the command, diagnostic request and reply.
   The protected phase 2 route stays on CAN FD.
   Compare no diagnostics, a short read and repeated multi-frame reads.
   Vary CAN priority, ISO-TP block size and separation time independently.
   For long replies configure `blockSize` and `stMin` on the receiving
   gateway and verify the values in its Flow Control frames.
   Compare Ethernet-only contention and CAN-only contention against
   both links shared. Keep the control path fixed. Record diagnostic
   releases at each link's ingress in the shared run and replay them
   only on the contested link in each isolation run. Report these as
   load replays, since replay bypasses end-to-end flow control.

### Independent checks and acceptance experiment

Pin peer releases, configuration and capture tools with the fixtures.
Generate requests and decode replies with [udsoncan](https://udsoncan.readthedocs.io/en/latest/udsoncan/services.html).
Exercise discovery, routing activation and diagnostic exchange with
[python-doipclient](https://python-doipclient.readthedocs.io/en/latest/).
Use [Linux SocketCAN ISO-TP](https://docs.kernel.org/networking/iso15765-2.html)
with two peers on one virtual CAN interface for reference frame sequences
and flow control.
Record both directions with an independently scripted ECU and compare
the captures with RODAS using Wireshark. Match the DID codec, addressing,
block size and separation time. Compare reassembled TCP messages across
different read boundaries. Report replayed vectors separately from live
interoperability. Measure deadlines in simulation time, since host
scheduling and virtual CAN do not reproduce bus arbitration.

Ask for the same record by direct CAN, direct IP and routed IP-to-CAN.
Compare the complete returned UDS bytes. With normal addressing and
eight-byte Classical CAN frames, a 17-byte value plus the positive service
byte and two DID bytes gives 20 bytes. Require six in the First Frame and
seven in each of two Consecutive Frames. Set block size zero for that run.
For load experiments, set a positive block size and choose a record
that needs more Consecutive Frames than fit in one block. Verify a second
Flow Control frame before measuring the effect of block size.

In a run with a positive DoIP acknowledgement, suppress delivery of the
gateway's Flow Control frame at the ECU's transport input while preserving
CAN transmission confirmation. Measure the ECU's wait for Flow Control
(`N_Bs`) from First Frame confirmation (`SWS_CanTp_00315`) and the
gateway's wait for a Consecutive Frame (`N_Cr`) from confirmation of
its Clear To Send frame (`SWS_CanTp_00312`). Set client and gateway
timeouts beyond both transport deadlines. Run long enough to observe
both [timeout paths](../../tests/protocol/isotp/Iso15765Timeouts.test).
Check that each endpoint aborts and reports failure to its upper layer
(`SWS_CanTp_00316` and `SWS_CanTp_00313`). Require zero complete records at the
tester. Separately, delay an old reply across a reconnect. Change the
ECU's test value before requesting the same DID again. Verify that a
request during quarantine cannot reach the ECU, the old reply never
reaches the new connection and a fresh read returns the changed value.

Join the Ethernet capture, SocketCAN capture and actuator trace by the
configured route, request and timing. Report acknowledgement delay,
time to final response, incomplete transactions by cause, brake queueing
time and missed brake deadlines. Match samples across runs by sample ID
and creation time. Count commands missing at the deadline even when no
frame was ever queued. Attribute a new miss to diagnostic traffic only
when the same sample met its deadline in the matched control. Report
baseline misses separately.

A low-priority CAN diagnostic frame already transmitting when a brake
command arrives can still delay it.
Occupy the bus with a fixed preceding frame and queue a diagnostic
response during it. Measure the next start of frame with no brake traffic.
In one run have a separate controller queue a lower-ID brake frame
before the preceding frame finishes. Require the brake frame to win
arbitration. In another run queue it after the diagnostic frame has
started and require it to wait until the bus is free. Compare each
brake delay with its own matched run without the diagnostic response.
Use a fixed deadline and count acceptance exactly at the deadline as
on time.

## Verification and delivery

For each phase, deliver the source and configuration, focused fixtures,
a runnable comparison with a documented command, a short interpretation
guide and a trace that explains one result. Preserve the original scenarios
and their inputs. Record the framework revisions, build mode, configuration,
seed, SUMO step where applicable, observation interval and units. Match
input traces across comparisons and report losses alongside latency.
Distinguish standard requirements, implementation choices and scenario
parameters in each guide.

| Phase | Existing regression checks | New evidence to require |
| --- | --- | --- |
| 1 | [VAM codec](../../tests/unit/VamCodec_1.test), [BTP routing](../../tests/protocol/itsg5/BtpDemultiplexing.test), Salzburg | Independent CPM bytes, selection boundaries, mixed ports, stale observations and crossing response |
| 2 | [Brake snapshot](../../tests/unit/BrakeCommand_1.test), [gateway routing](../../examples/automotive/gateway/routing.md) | Profile vectors, per-stream state, protected route capacity and fault recovery |
| 3 | [MAPEM](../../tests/protocol/itsg5/MapemDissemination.test), [SPATEM](../../tests/protocol/itsg5/SpatemDissemination.test), [phase control](../../tests/misc/sumo/SumoTrafficLightControl.test) | Independent request and status bytes, conflicting requests, cancellation and observed clearance |
| 4 | [Discovery and provider](../../tests/protocol/someip/), [platform examples](../../examples/automotive/platform/) | Scripted service peers, transport boundaries, stream-to-queue mapping and one delivery per sample after a path failure |
| 5 | [Read](../../tests/module/uds_read_data.test), [unknown DID](../../tests/module/uds_unknown_did.test), [ISO-TP](../../tests/protocol/isotp/) | AUTOSAR requirement checks, versioned peer traces, timer boundaries, transport failures and shared-link delay |

Use [the build instructions](../../README.md#build-on-linux) and
[fixture runner](../../tests/README.md#native-fixtures). Run focused debug
fixtures as each change lands. Use the extended build for ITS-G5 comparisons
and exercise the wired examples against stock INET as well. Rebuild for
release and check the observable results explicitly wherever an assertion
would disappear. For each new behavior, perturb one expected field, event
order or deadline in an isolated run and confirm the check detects it.

Follow the [per-file review workflow](../../tests/quality/README.md#review-a-change)
before committing or pushing test changes. Include each test, claims,
independent review and generated status together. Run
`python3 tests/quality/report.py --write`, `make check-python` and
`make check`. Keep working outputs in `out/` and publish completed suite
reviews under [tests/reports](../../tests/reports/README.md).
