# RODAS automotive network extensions

**Implementation plan · 27 December 2026 · Baseline `11c27e61cadb`**

[Phase 1](../../examples/automotive/acf/README.md) connects two CAN buses
through a pair of IEEE 1722 gateways. Phase 2 puts a bursty camera
on the same backbone. These experiments
let a researcher ask how long a gateway can wait to fill an Ethernet
packet before a command misses its deadline, and whether limiting the
camera traffic changes the answer.

The [existing gateway](../../examples/automotive/gateway/README.md)
sends eight data bytes using experimental EtherType `0x88B5`. The
[zonal experiment](../../examples/automotive/communications.md#following-a-command)
already measures a command from wheel sampling to actuation. At the
published release times, ordinary Ethernet took at most 325.90 µs and the
selected gate schedule took 1,130.33 µs. A different schedule missed
the 2 ms deadline for all 13 samples. Those results describe the original
wheel application. A tunnel adds two CAN buses and a batching decision,
so it needs its own baseline.

## Implementation results

Each numbered phase now has an executable comparison. The table separates
what the runs establish from the work required for broader use. The numbered
sections below retain the original acceptance targets and describe the
implementation sequence. Keep this plan open for the outstanding items.
The [earlier communications plan](../done/automotive-communications.md)
covers the starting models.

| Phase and experiment | Observed outcome | Remaining scope |
| --- | --- | --- |
| [1. CAN over Ethernet](../../examples/automotive/acf/) | A 1 ms wait packed ten records into four frames within the 2 ms budget. | The [mixed traffic comparison](../../examples/automotive/policing/#how-much-time-should-the-gateway-reserve) now exercises per-ID ingress budgets. Validate further profiles and peers beyond the selected ACF subset. |
| [2. Stream policing](../../examples/automotive/policing/) | The unpoliced burst delayed all ten tunnel records past 2 ms. With policing, waits of 0, 250, 500 and 1,000 µs all passed. | The checker now compares recorded rejection reasons with calculated decisions. Full 802.1DG station checks and three-colour metering remain open. |
| [3. Pedestrian CPM](../../examples/automotive/perception/) | Pycrate reproduced 120 logged CPMs, including vehicle reports generated 103 ms after measurement. The blocked control gave no warning. | The [multi-object comparison](../../examples/automotive/perception/multi.md) adds association, noisy detections, segmentation and sampled clearance. Sensor calibration, dense radio traffic and signed reports remain open. |
| [4. Network management](../../examples/automotive/management/) | [LIN request 42](../../examples/automotive/wakeup/) led to confirmation after 3.492 ms. A [parallel UDP exchange](../../examples/automotive/recovery/) took 18.34 µs. | The [controller](../../examples/automotive/readiness/) and [queued unlock](../../examples/automotive/unlock/) comparisons use ideal wake filtering. Hardware decoding, full CanNm and UdpNm procedures and measured power remain open. |
| [5. Onboard authentication](../../examples/automotive/authentication/) | Three paths carried all four protection choices. A valid command verified at expiry never applied. | The [freshness comparison](../../examples/automotive/freshness/) tests low-byte wrap, cold initial conditions and full-counter exhaustion. Exchanging synchronization messages, changing keys and measuring hardware costs remain open. |
| [6. Dynamic signs](../../examples/automotive/ivim/) | With [fixed recognition](../../examples/automotive/sign/), early radio advice gave 4 m/s at entry, late advice and the sign alone 7.75 m/s. | Replace the private unsigned message with the matching CEN ISO/TS 19321 definitions and verified IVIM encoding. Add authorization and the intersection scenario. |
| [7. Ethernet at the edge](../../examples/automotive/edge/) | Three bus configurations delivered all 30 updates. [Backbone preemption](../../examples/automotive/backbone/) shortened urgent delivery from 97.090 to 7.730 µs. | Independent CAN wire-bit accounting, load sweeps and autonomous master selection. The two-domain switch is scripted. |
| [8. Heavy vehicles](../../examples/automotive/trailer/) | Both listeners reported an interrupted transfer. The [capture](../../examples/automotive/reconnect/) contains 20 ordered frames, a gap from 215 to 300 ms and two complete records on the new address 0x82. | Full NAME and address management, arbitrary interruption, directed recovery and independent diagnostic captures against the applicable SAE clauses. |
| [9. Import](../../examples/automotive/import/) | Four CAN frames matched by release and bytes. A second mapping changed the endpoints, identifier, rate and data. A two-actor scenario reproduced all 60 SUMO samples. | Extend the restricted Classical CAN mapping to SOME/IP, Ethernet, VLAN, E2E and SecOC. The driving subset uses an existing road network. |
| [10. Sidelink](../../examples/automotive/sidelink/) | The small resource grid delivered ten warnings with no competitor, five with the visible competitor and zero with a hidden peer. | Validate an NR stack, sensing procedure, control channels and propagation before drawing radio-performance conclusions. |

### Reproduce the comparisons

Use the [extended build](../../COMPATIBILITY.md) for all examples together.
The reference runs use OMNeT++ 6.5.0, extended INET staged tree
`a89dc9f21ee31a6dc6c08a23764506a74545fb8c` and SUMO 1.25.0.
The [authentication](../../examples/automotive/authentication/) and
[CPM](../../examples/automotive/perception/) references also need the
libraries and schema files listed there. The [scenario importer](../../examples/automotive/import/)
uses SUMO's Python TraCI tools. Set `SUMO_HOME` if they are installed
outside the default `/usr/share/sumo` tree. Set `INET_ROOT` to the prepared
checkout and run the comparisons from the repository root. The subshell
keeps the build environment and error handling local to this run.

```bash
(
    : "${INET_ROOT:?Set INET_ROOT to the prepared extended INET checkout}"
    source setenv || exit 1
    set -e
    make MODE=release -j3
    for experiment in acf policing perception management wakeup recovery \
        readiness unlock authentication freshness vehicle sign edge \
        backbone reconnect import sidelink
    do
        python3 "examples/automotive/$experiment/check.py"
    done
    python3 examples/automotive/perception/check_cpm.py ../rodas-standards/source/etsi
    python3 tests/quality/report.py
    make check MODE=release
)
```

The perception runner includes the private roadwork controls and the
management runner includes the trailer controls. The additional CPM runner
uses separate ASN.1 inputs. The [test register](../../tests/STATUS.md) records
the scope of each regression. The [integrated vehicle](../../examples/automotive/vehicle/)
combines the tunnel, policing, controller wake and brake authentication.
The two other integrated showcases and the Ethernet edge extension remain open.

### Verification record

On 29 December 2026, the 11 stock and 18 extended release comparisons
listed in the [CI workflow](../../.github/workflows/verification.yml) passed
locally, including the independent CPM decode. The edge and backbone
comparisons initially failed with the shortened native-test NED path.
Both passed with the full path, which the extension step now uses. These
runs exercised the comparison scripts locally. Hosted execution and
artifact delivery still need verification.

The [policing checker](../../examples/automotive/policing/check.py) printed
identical summaries for all 43 cases with stock release, extended release
and extended debug. In separate replays of extended release observations,
it rejected a 1 ps shift in batch closure, an oversize rejection relabelled
as back pressure and a 1 ps shift in a meter rejection. Initialization
also rejected duplicate IDs, an out-of-range ID, a negative budget and a
reserve expressed in bytes.

The original [test register](../../tests/quality/reviews.csv) contained separate
black-box reviews for 19 new test files covering 76 regression claims.
The release smoke run and Python checks passed. The CPM, brake command
and ACF unit fixtures passed in extended debug and release and in stock
release. Stock release also ran the wired policing, edge, backbone,
management, wake-up, UDP, trailer and reconnect comparisons. These runs
establish the recorded observations for the named configurations.

The three wake experiments use different startup delays.

| Experiment | Startup delay | Observation |
| --- | ---: | --- |
| [CAN controller](../../examples/automotive/readiness/) | 600 µs | The receiver acknowledged the fourth attempt. |
| [Door lock](../../examples/automotive/unlock/) | 4 ms | Full and selective wake both took 10.643 ms from the handle event to confirmation of request 42. The lock returned to sleep at 80.803 ms of simulation time. |
| [Brake receiver](../../examples/automotive/vehicle/) | 500 µs | The fifth attempt reached the receiver. Policing reduced the time from admission to authentication from 5.871 ms to 1.045 ms. Adding a 1.25 ms batching delay raised it to 2.245 ms, beyond this experiment's 2 ms target. |

With identical captured counters 257 through 265, a receiver initialized
at 0 accepted none and one initialized at 256 accepted all nine.
The readiness, unlock, freshness and vehicle checkers
rejected changes to the recorded ACK port, the final lock state, a tag
at the counter boundary and a destination CAN byte, respectively.

The reconnect check rejected out-of-order frames, a frame inside the
disconnect interval and a payload mismatch at one listener. The second
ARXML mapping produced four frames with identifier `0x321` at 250 kbit/s.
Forcing the original identifier `0x100` failed the capture comparison.
Other checks rejected a changed CAN authentication tag, an altered
received DENM and a missing meter rejection. These changes affected
copies of the evidence or temporary inputs.

## Conventions for every phase

1. **Fix the scope.** Record the edition, clauses, supported roles, wire
   fields, timers and omissions alongside each example. Check the indexed
   standards corpus first. A public summary establishes scope only. With
   independent vectors, report agreement on the tested bytes. Reserve
   interoperability claims for exchanges with an identified peer. Separate
   scenario thresholds and controller policy from protocol requirements.
2. **Preserve the comparison.** Add opt-in modules or configurations.
   Keep the existing examples and their expected results. Start with one
   deterministic exchange, introduce one fault and then sweep the variable
   that could change the decision.
3. **Trace the same observation.** Record source, stream, source sequence,
   generation time, stage, simulation time, local clock time where relevant,
   outcome and reason. Use a separate run-local identifier across sequence
   wrap and restarts. Record parent and child identifiers for aggregates,
   copies and fused observations. Keep this bookkeeping out of wire bytes
   and out of the controller's inputs.
4. **Account for every input.** Match generated observations to their
   final outcomes per intended receiver. At the end of observation classify
   each input once by first valid delivery (on time or late), confirmed
   suppression or loss of all copies, or unresolved delivery. Record the
   stage at which a sample was suppressed. Count duplicate deliveries
   and individual copy drops separately. Define the deadline origin and
   include equality as on time unless the protocol says otherwise. Stop
   generation early enough to observe the last deadline. For motion, record
   both command application and the first changed SUMO sample.
   Compare fixed trajectory replays first. In closed-loop runs match initial
   conditions, demand and random inputs, then let trajectories diverge.
5. **Make faults reproducible.** Start with a scenario table giving
   component, trigger, duration and effect. Log when the effect actually
   starts and ends. Reuse INET's scenario manager for link changes and
   existing RODAS fault controls where possible. Add a common reader when
   a second example needs the same operation.

For example, if a packet carrying updates 41, 42 and 43 is dropped,
record one Ethernet loss. Count three missing updates only if no copy
arrives. If a redundant copy arrives in time, count each update once
at the receiver. A packet count
alone cannot distinguish these outcomes.

## 1. CAN over Ethernet

**Implemented for the selected wire profile.** In the
[two-bus experiment](../../examples/automotive/acf/README.md), a 1 ms
timer carried ten updates in four Ethernet frames. All met the 2 ms
application deadline. A 4 ms timer sent one frame and all ten updates
were late. The example includes the optional switches and competing CAN
traffic. The camera in the diagram belongs to the combined experiment
with phase 2. Open1722 validation covers offline byte comparisons.

**Deliverable — One Ethernet frame or ten?** Connect two independent
Controller Area Network (CAN) buses through gateways that use the IEEE 1722
Audio Video Transport Protocol (AVTP) Control Format (ACF). Compare
immediate delivery with aggregation under identical CAN arrivals.

```mermaid
flowchart LR
    S[Sensor] --> A[Source CAN FD bus]
    A --> G[Encode and batch]
    G --> Z[Zone switch]
    C[Camera] --> Z
    Z --> B[Backbone switch]
    B --> D[Decode and route]
    D --> R[Destination CAN FD bus]
    R --> M[Actuator]
    X[Competing ECU] --> R
```

### Implementation sequence

1. **Define the supported wire format.** Use [IEEE 1722-2025](https://standards.ieee.org/ieee/1722/11685/)
   and pin a [COVESA Open1722](https://github.com/COVESA/Open1722)
   revision for independent byte examples. Start with native Ethernet
   and one time-synchronous control format (TSCF) stream carrying ACF_CAN
   messages. Fix the header version, clock domain and timestamp validity.
   Distinguish the [stream presentation time](https://www.autosar.org/fileadmin/standards/R24-11/CP/AUTOSAR_CP_SWS_IEEE1722TransportLayer.pdf#page=15)
   from the timestamp of each CAN message. Use a common ideal clock
   first. Specify when the listener releases a batch for transmission
   and account for any presentation wait separately from batching.
   Map bus number, base and extended identifiers, CAN FD flags,
   length, padding and message time. List unsupported combinations,
   including CAN XL and remote requests in the first version.
2. **Build the codec before the network.** Add a value type and byte
   encoder/decoder under [automotive/gateway](../../src/rodas/applications/automotive/gateway/).
   Feed it independent single-message and multi-message vectors. Cover
   zero and eight data bytes, the 8-to-12-byte CAN FD transition and
   64 bytes. Reject truncated records, inconsistent lengths and unsupported
   types before handing any part of a malformed batch to CAN.
3. **Connect two endpoints.** The current [CanGateway](../../src/rodas/applications/automotive/gateway/CanGateway.ned)
   inherits FlexRay startup behaviour and lacks an Ethernet input.
   Give the tunnel its own endpoint with Ethernet receive and transmit
   paths. Use [CanInd and CanReq](../../src/rodas/linklayer/can/common/CanTag.msg)
   for ingress and reinjection. Configure explicit one-way bus routes first.
   Prevent reflection on bidirectional routes. Check the original error
   state indicator in the tunnel. Specify whether the destination
   controller sets its own indicator when retransmitting. Arbitration,
   ACK and error handling are local to each bus. The gateway needs an
   ACK-capable peer on the destination bus even with a passive monitor.
4. **Implement and bound buffering.** Group compatible records by destination
   and stream. Compare immediate send, oldest-record timer, size threshold
   with a maximum wait, and earliest-deadline flush. Charge header and
   padding bytes against the payload budget. Flush before adding a record
   that would overflow it. For the experiment, flush a full batch on
   reaching its threshold and process timer expiry before a simultaneous
   arrival. Start the timer on the first record and never extend it.
   Derive the deadline policy from configured per-route remaining time
   budgets at ingress. Use the earliest pending expiry, independent of
   scoring metadata. Log overflow and discard any pending batch on crash.
5. **Add the second CAN bus to a new gateway example.** Start with one
   source, one receiver and no cross traffic. Add a competing destination
   ECU, then the zonal switches. Expose ingress, batch closure, Ethernet
   departure, decapsulation, second-bus confirmation and application receipt.
   Distinguish the timestamp sent on the wire from the simulation time
   used to score latency.

### Acceptance experiment

Send ten identifiable updates and verify the resulting CAN identifiers,
formats, lengths and data at an independent destination listener. Verify
the Ethernet bytes against the pinned peer in both directions. Vary
release time by one simulation tick around a flush deadline and test a
batch that fits exactly, then a record that forces a new packet. Drop one
known batch. Check precisely which updates disappear and that later batches
still arrive. Exercise stream sequence wrap and endpoint restart separately.

For a first sweep, submit ten eight-byte records 100 µs apart at the
encoder. Compare maximum waits of 0, 250, 500 and 1,000 µs with room
for all ten. With only the oldest-record timer, the expected batch sizes
are ten singles, 3+3+3+1, 5+5 and 10 respectively. At 500 µs the sixth
arrival starts a new batch. At 1,000 µs the first record waits 1 ms.
Keep the encoder running past the last timer. These are synthetic
encoder inputs. Once CAN arbitration is enabled, derive the expected
batches from actual ingress times. Plot gateway wait, Ethernet occupancy
and destination arbitration delay against maximum batch age.

## 2. Stream policing

**Deliverable — The malfunctioning camera.** Determine whether a switch
can limit excess camera traffic while preserving both command deadlines
and useful camera throughput.

### Implementation sequence

1. **Reproduce the original network.** Extend [zonal.ini](../../examples/automotive/diagnostics/zonal.ini)
   in a separate experiment using [ZonalNetwork](../../examples/automotive/diagnostics/ZonalNetwork.ned).
   Keep the 100 Mbit/s links, 1,200-byte camera payload every 200 µs,
   300-byte radar payload every millisecond and 10 ms wheel period.
   Camera payload alone contributes 48 Mbit/s. Calculate Ethernet
   occupancy separately, including the actual encapsulation.
2. **Introduce a controlled overload.** Keep a normal interval before
   and after one burst. Verify the traffic arriving at the switch.
   A single 100 Mbit/s input cannot deliver more than its line rate.
   If necessary, add a second camera that sends only during the burst.
   Keep the same topology in the no-burst control. Two continuously
   active baseline cameras plus radar would already offer 98.4 Mbit/s
   before adding UDP, IP or Ethernet overhead. Require stable queues
   before the burst, growing backlog or drops at the unpoliced uplink
   during it and a return to baseline afterwards. Extend the run if
   needed for draining. Sweep burst phase relative to wheel generation.
3. **Configure the ingress pipeline.** Start from INET's
   [token-bucket example](https://inet.omnetpp.org/docs/showcases/tsn/streamfiltering/tokenbucket/doc/index.html).
   Identify the camera by ingress and stream mapping at the zone bridge.
   INET's `SimpleIeee8021qFilter` supplies gate, meter and colour filtering.
   Add a size check before the gate if the selected filter lacks it.
   Count service data unit bytes at the specified layer and document
   any overhead charged by the meter. Start with a two-colour token bucket
   and drop excess traffic. Test timed ingress gating separately.
   Let unmatched traffic pass, including discovery and return traffic.
   Record the classification and rejection reason for each dropped frame.
4. **Check the selected mechanisms.** Map size filtering, gates and
   metering to [IEEE 802.1Q-2022](https://standards.ieee.org/ieee/802.1q/10323/)
   §§8.6.5.3.1, 8.6.5.4 and 8.6.5.5. Check the station requirements in
   [802.1DG-2025](https://1.ieee802.org/tsn/802-1dg/) §5.7 against the
   actual meter and byte accounting. Document differences in the
   [compatibility table](../../COMPATIBILITY.md#automotive-ethernet).
   Verify each applicable automotive profile requirement separately.
5. **Separate the effects.** Compare ordinary forwarding, strict priority,
   time-aware egress gates, ingress policing alone and policing with
   time-aware egress gates. Match priorities and queue mappings across
   each pair used to estimate the effect of policing. Use the replicated
   wheel stream for a separate one-link failure experiment. Its two
   paths share bridges.

### Acceptance experiment

Send a frame at the configured size limit and one byte above it. At a
fixed rate and initial token count, hand-calculate which packets consume
the last tokens and when the next packet can pass. Check both sides of
a gate transition and include an unclassified stream. Compare ingress,
egress and drop records to distinguish source backlog from switch rejection.

For the original 150 ms workload, reconcile all 13 wheel sample IDs against
the 2 ms sample-to-actuation deadline. Report admitted and delivered
camera payload bytes per second, camera backlog and radar losses alongside
deadline misses. For longer runs use the full generated ID sequence
instead of the original 13. Keep a control where the wheel gate itself
opens too late. Policing cannot repair that schedule.

For the joint experiment, send the phase 1 tunnel through the same
zone-to-backbone output as the camera. Hold the destination CAN workload
fixed. Repeat each batch wait with policing off and on, first without
the burst and then with it. For each traffic and policing combination
report all tested waits that delivered every command within a chosen
2 ms budget from generation to destination receipt, including an empty
set if none passed. A longer wait can align with a gate opening, so the
largest passing wait does not establish a bound. Report this comparison
separately from wheel actuation.

## 3. Cooperative perception

The [multi-object implementation plan](multi-object-perception.md) expands
this experiment into six stages, from two pedestrians in one message to
measuring warning quality and vehicle response under radio load.

**Deliverable — Behind the delivery van.** A moving vehicle and a roadside
sensor observe a pedestrian intermittently. Can the approaching car use
those observations to recognize a conflict earlier without issuing more
false warnings?

### Implementation sequence

1. **Keep the Salzburg cyclist as a control.** Reproduce the
   [fixed-source comparisons](../../showcases/wireless/itsg5/salzburg/omnetpp.ini).
   [CpmService](../../src/rodas/applications/its/CpmService.cc) currently
   selects two named vehicles from a stationary sensor. Create a separate
   network with walkable lanes, a moving observer and an occluding van.
   Enable [observePedestrians](../../src/rodas/mobility/sumo/SumoScenarioManager.ned)
   and read `pedestrians.samples` alongside vehicle snapshots, including
   arrivals and departures. Generalize the existing local
   [SensorFrame](../../src/rodas/applications/its/CpmCodec.h) output into
   a shared input for local perception and CPM generation. Preserve the
   measurement pose, time and availability time through processing delay.
   Only the sensor and scoring code may read the other road users' true
   SUMO identities and states.
2. **Support a moving origin.** Follow [ETSI TS 103 324 V2.1.1](https://www.etsi.org/deliver/etsi_ts/103300_103399/103324/02.01.01_60/ts_103324v020101p.pdf)
   §§6–7 and Annex A. Add the originating vehicle container and pedestrian
   classification. Express vehicle sensor coverage in body coordinates
   and planar object offsets along east and north relative to the
   specified reference point. Keep the vehicle's front centre distinct from the
   detected object's centre. Convert the observed centre to scene
   coordinates at measurement time, then subtract the origin carried by
   the report. For a stationary object at 30 m east and a sensor moving
   from 10 to 12 m east before report generation, the encoded offset
   is 18 m if the report uses the 12 m origin. Preserve measurement age.
   Check reconstructed position analytically and encoded bytes with
   an independent ASN.1 encoder.
3. **Model visibility.** Start with a range and viewing angle plus a
   geometric line-of-sight test against the van. Add camera, radar and
   lidar parameter sets for sampling, delay, uncertainty and missed
   detections. Preserve an ideal sensor control. Label uncalibrated
   parameters as sensitivity choices.
4. **Select objects before transmission.** Use §6.1.2.3 with
   `ObjectInclusionConfig=1`. Both pedestrians and cyclists are Type A.
   Extend the group trigger in `CpmService` and the decision in
   [Track::due](../../src/rodas/applications/its/CpmCodec.cc). Adopt the
   recommended group refresh at half the maximum generation interval
   for eligible Type-A tracks. For Type-B vehicles, compare positions
   in a common fixed frame in both selection and utility scoring.
   Observer motion alone must not count as object displacement.
5. **Associate observations.** Keep the existing per-sender history.
   Use station ID and local object ID together. Reconstruct measurement
   time, transform into a common frame and predict to the same decision
   time. Start with the freshest observation. Then compare a configurable
   fusion rule with explicit distance and velocity thresholds. Keep
   ambiguous matches separate. Expire tracks and handle reused IDs.
6. **Connect the predictor.** The [original receiver](../../src/rodas/applications/its/sumo/VamCrossingDetector.cc)
   selected cyclists. Add a pedestrian-capable predictor using the same
   geometry for all sensor combinations. Specify the conflict point
   explicitly because the current detector assumes the scene origin.
   Keep single-command braking for the first comparison. The current
   [sender](../../src/rodas/applications/automotive/vehicle/BrakeCanApp.cc)
   rejects a local detector in multi-event mode. To support repeated
   warnings, add a dedicated input for local actions with distinct IDs,
   renewal, withdrawal and expiry. Combine their deadlines with active
   radio warnings before emitting numbered snapshots. Clearing a local
   alarm must preserve any outstanding radio request.
7. **Introduce radio load last.** Keep the car's sensor enabled. Compare
   it alone, with each external source separately and with both sources
   together. First replay identical underlying observations with
   fixed delivery. Then send Collective Perception
   Messages (CPMs) over ITS-G5 with constrained message size, delayed
   segments and congestion control. Record what was observed, selected,
   transmitted, received and used. Keep the original unsigned mode for
   these comparisons and record the missing signature and authorization
   checks as limits on ETSI coverage.

### Acceptance experiment

With enough payload capacity, stagger first detection of a cyclist and
a pedestrian. Verify both eligible tracks are selected when only the
older one reaches the group refresh threshold. Move the observer past
a stationary car and isolate displacement from all other triggers.

Use two senders reporting the same pedestrian under different IDs and two
different pedestrians with the same sender-local ID at different stations.
Check duplicate tracks, mistaken associations and stale observations.
Retain the Salzburg 250 ms and 251 ms age controls. Change the receiver's
decision time without moving the measurement time. Hiding every sensor's
view from startup must prevent detection through this path. For a
mid-run obstruction, verify expiry of the last usable track separately.

Score first valid detection, false alarms in a non-conflict run, object
age, channel occupancy, braking time and minimum clearance. Repeat at a
finer SUMO step and report whether the ordering changes. Separate
reconstruction errors from motion sampling effects.

## 4. Network management

**Deliverable — Unlocking a parked vehicle.** Compare always-active,
whole-vehicle wake-up and selective wake-up for the same door request.
Measure from the handle event to the first matching unlock confirmation.
Count unanswered requests as failures. Integrate energy over the same
parking and service interval in all three runs.

### Implementation sequence

1. **Start with one CAN cluster.** Add a network management module under
   [automotive applications](../../src/rodas/applications/automotive/).
   Give each electronic control unit (ECU) a local communication request
   and release interface. Use two controllers and a passive monitor.
   Send management frames over the actual CAN bus so arbitration can
   delay them. Keep transceiver readiness, ECU startup and application
   availability observable separately. On each [CanNode](../../src/rodas/node/can/CanNode.ned)
   register one CAN receiver with the application dispatcher. Route
   management and service traffic by interface and identifier inside
   that receiver. INET rejects competing registrations of the same
   protocol and service primitive on different dispatcher gates.
2. **Implement AUTOSAR Classic R24-11 [CanNm](https://www.autosar.org/fileadmin/standards/R24-11/CP/AUTOSAR_CP_SWS_CANNetworkManagement.pdf).**
   Model Repeat Message, Normal Operation and Ready Sleep within Network
   Mode, then Prepare Bus-Sleep and Bus-Sleep. Document each transition's
   trigger, timer origin, cancellation rule, transmitted message and
   upper-layer notification. In Bus-Sleep, a received management message
   signals the upper layer. Model its startup decision separately
   (SWS_CanNm_00127 and SWS_CanNm_00128). Use an explicit transceiver
   wake event and readiness delay for a sleeping receiver. Set the
   monitor to `listenOnlyMode`. Suppress the sleeping controller's ACK
   until it is ready. Test the first sender's retries before readiness
   and its recovery when a peer can acknowledge.
3. **Connect the door.** Reuse the [LIN wake pulse and readiness delay](../../examples/automotive/lin/README.md).
   Use the first CAN controller as the body controller and the second
   as the lock ECU. Connect the body controller to the
   [LIN example](../../examples/automotive/lin/LinBodyNetwork.ned).
   A local handle event wakes LIN when needed. After readiness, carry
   the request number in a scheduled door response. The body controller
   requests CAN communication and sends the numbered command to the lock
   ECU, which confirms execution on CAN. Stop timing at the controller's
   receipt of this confirmation. Compare buffering until the peer is ready
   with rejecting requests during startup in a separate experiment.
4. **Add [UdpNm](https://www.autosar.org/fileadmin/standards/R24-11/CP/AUTOSAR_CP_SWS_UDPNetworkManagement.pdf)
   on a second cluster.** Use the body controller as the gateway.
   Give it separate state and timers for each network. Exercise a
   diagnostic exchange over both networks with a remote UDP peer. Then
   add a third, unrelated ECU to the CAN cluster. Use the same three
   CAN controllers and UDP peer in all power comparisons. Map each
   service to the partial networks it needs. Keep logical participation
   separate from physical wake filtering. Compare full and selective wake
   using explicit wake-capable hardware models or a labelled ideal
   filter. Report network management messages, link power and ECU power
   separately. Do not infer physical sleep from lack of application data.
5. **Account for power.** Integrate time in each measured state multiplied
   by its configured power in watts. Report joules per component and
   for the whole interval. Add transition energy only if the power model
   excludes it. Publish state residence times even when no calibrated
   power data are available.

### Acceptance experiment

Request CAN communication on both controllers in the two-node case,
then release both requests and observe each controller reach sleep. Repeat with
one request held, a lost management frame, a new request during shutdown
and arrivals immediately before, at and after timeout. Check that obsolete
timers cannot put a newly requested network back to sleep. Observe the door
response on the wire and the service result at the requester. Verify an
unrelated controller wakes under the whole-vehicle policy and stays
asleep under the selective policy. Check that the same unlock succeeds
in both runs before comparing energy for equivalent service. Recalculate
energy from the transition trace, including the final open interval.

## 5. Onboard authentication

**Deliverable — The authenticated brake command.** Compare plain commands,
AUTOSAR end-to-end protection (E2E), Secure Onboard Communication (SecOC)
and both together. Measure which bytes, processor work and queue delays
change whether an actuator can apply a fresh command.

### Implementation sequence

1. **Specify one endpoint contract.** Pin the [AUTOSAR R24-11 SecOC protocol](https://www.autosar.org/fileadmin/standards/R24-11/FO/AUTOSAR_FO_PRS_SecOcProtocol.pdf).
   Select a single secured message layout, data identifier, freshness
   provider, authentication algorithm, transmitted field lengths and
   startup policy. Record the authenticated byte range and the treatment
   of transport padding. Use synthetic test keys and an established
   library. Keep optional library support isolated from ordinary builds.
2. **Prepare independent vectors.** Start with the eight-byte
   [brake snapshot](../../src/rodas/applications/automotive/vehicle/BrakeCommand.h).
   In the combined experiment, produce the existing 12-byte E2E Profile 5
   unit first, authenticate it as an opaque payload, verify SecOC on
   receipt and then run the [E2E receiver](../../src/rodas/applications/automotive/e2e/Protection.h).
   Document this ordering as the selected integration. Check known inputs
   with a separate reference implementation.
3. **Make length constraints explicit.** Compute the secured length before
   selecting a CAN FD data length. The baseline [gateway routes](../../src/rodas/applications/automotive/gateway/CanGateway.ned)
   accept only specific sizes, and the [actuator](../../src/rodas/applications/automotive/vehicle/BrakeActuator.cc)
   originally extracted 12 protected bytes. The [command adapter](../../src/rodas/applications/automotive/vehicle/PlatformAdapters.cc)
   now accepts 8, 12 or 16 bytes according to the selected profile.
   Configure the sender, route, adapter and receiver together. Distinguish
   the eight application bytes, the reserved byte inside the E2E unit
   and padding outside SecOC. Test the smallest
   fitting CAN FD length and the next smaller length. Reject configurations
   exceeding the FlexRay slot capacity. If a larger slot is needed,
   repeat every control at that same capacity.
4. **Connect the endpoints.** Begin with direct CAN FD and the
   [multi-event sender](../../src/rodas/applications/automotive/vehicle/BrakeCanApp.cc).
   Use three separate routes with the same snapshot source and receiver
   policy. Run direct CAN FD, CAN FD to a static FlexRay slot, and CAN FD
   across the phase 1 tunnel to a second CAN FD bus. Gateways forward the
   secured bytes unchanged. Use the same verification logic at
   `BrakeCommandSink` and `BrakeActuator`. Keep authentication, freshness,
   E2E state and application expiry as distinct decisions.
5. **Charge processing time.** Schedule generation and verification
   jobs on the [ECU model](../../src/rodas/applications/automotive/gateway/AutomotiveEcu.ned).
   Allocate the serial at job admission. Freeze the snapshot and
   creation time so two queued updates retain distinct identities.
   Apply a decision only at completion. Compare zero simulated cost, fixed service time
   and contention.
   Use measured device costs only with hardware and workload provenance.
   Keep the host library's execution time separate from simulated time.
6. **Exercise restarts.** Start with explicit initial freshness state.
   Add a sender restart and a receiver restart independently. Integrate
   phase 4 wake-up once the standalone behaviour is known. Trace the
   first acceptable command after synchronization and the behaviour of
   any previously active command during the gap.

### Acceptance experiment

Use the same warning, update and cancellation times in all four variants.
Warm up E2E receivers with enough good units to reach the valid state.
Check duplicates, missing updates and a command that expires while queued.
A nonzero request completing at or after expiry must never start braking.
Check a fresh zero-duration cancellation separately because it releases
the brake. Also cancel just one of two active causes and verify the
remaining cause still requests braking. In SecOC runs, an invalid
authenticator must leave E2E and application state untouched, including
the original expiry timer. In the
combined run, authenticate a unit with a bad E2E checksum as a separate
control. Verify which check rejected it and that recovery follows the
configured policy.
For a repeated static FlexRay slot, distinguish a new reception from a
new application update. Report payload bytes, bus time, processor wait,
verification result, accepted serial and actual actuation time.

## 6. Dynamic road signs

**Deliverable — Moving roadworks.** A roadside unit changes a temporary
speed limit while two vehicles approach from opposite directions.

1. Pin [ETSI TS 103 301 V2.3.1](https://www.etsi.org/deliver/etsi_ts/103300_103399/103301/02.03.01_60/ts_103301v020301p.pdf)
   §7 and Annex A, the referenced CEN ISO/TS 19321 payload definitions
   and the matching ASN.1 modules. Use BTP port 2006 from
   [TS 103 248 V2.5.1](https://www.etsi.org/deliver/etsi_ts/103200_103299/103248/02.05.01_60/ts_103248v020501p.pdf).
   Begin with one geographic zone, travel direction, time interval and
   speed restriction. Verify encoded messages independently.
2. Add an Infrastructure to Vehicle Information Message (IVIM) service
   beside [MAPEM and SPATEM](../../src/rodas/applications/its/).
   Track provider identity, message identity, timestamp and status.
   Send new messages, repeat them on request and retain their identity
   across updates. Under §7 a cancellation carries the last information
   timestamp. A strictly newer timestamp rule would lose it. For this
   receiver, let cancellation take precedence at equal time and retain
   that decision through the prior validity window. Treat negation by
   another organization as a separate follow-up.
3. Extend the [intersection scenario](../../showcases/wireless/itsg5/sumo/intersection.ini).
   Apply a separate SUMO speed request only for a matching approach.
   Withdraw it on cancellation, expiry or exit without clearing a
   simultaneous brake request. Model a roadside sign with a fixed
   recognition point in every run. Compare that control with timely and
   delayed advance advice, using the same speed policy after recognition.

**Acceptance.** Repeat the last update after cancellation and verify it
cannot restore the limit. In another run lose every cancellation copy
and verify local expiry. An opposite-direction vehicle must ignore the
advice. Record the active limit, its owner, withdrawal time and entry speed.
Label the initial unsigned runs as application experiments until the
security requirements are implemented and checked.

## 7. Ethernet at the vehicle edge

**Deliverable — Which networks can carry the same body signals?** Keep
the edge bus comparison independent of backbone scheduling.

1. Replay identical signal releases and deadlines over CAN FD and a
   10BASE-T1S multidrop bus. Reuse INET's `EthernetPlcaInterface` and
   `examples/ethernet/TenBaseT1S`. Configure the Physical Layer Collision
   Avoidance (PLCA) coordinator, node IDs, unused opportunities and burst
   limits. Record the actual framing overhead for each network.
   Use [IEEE 802.3cg](https://standards.ieee.org/ieee/802.3cg/7308/)
   for the selected link behaviour.
2. Keep the edge fixed and replay the same arrivals at a congested
   backbone port. Compare strict priority, credit-based shaping (802.1Qav),
   asynchronous traffic shaping (802.1Qcr) and the existing time-aware
   scheduler. Start with INET's `showcases/tsn/trafficshaping` and
   [802.1Q-2022](https://standards.ieee.org/ieee/802.1q/10323/)
   clauses 34 and 47. Publish the traffic budgets and queue mappings.
3. Add frame preemption (802.1Qbu and 802.3br) independently. Place an
   urgent frame just after a camera frame begins and observe the allowed
   interruption point, fragment overhead and completion of both frames.
4. Extend [SyncOutage](../../examples/automotive/timing-transport.md)
   with a second time source. Separate scripted failover from actual
   master selection. Check what the selected INET build supports before
   claiming IEEE 802.1AS election behaviour.

**Acceptance.** Reconcile each source update with a receiver and account
for idle transmission opportunities. Verify queue service against a
hand-worked short schedule. Vary clock drift and fault time. Report age,
jitter, missed deadlines and recovery interval. Keep voltage behaviour
and cable qualification outside the packet model.

## 8. Heavy vehicles

**Deliverable — A trailer joins a running tractor.** Extend the
[existing J1939 transport](../../examples/automotive/j1939/omnetpp.ini)
beyond static addresses and a single transfer.

1. Pin [SAE J1939-81](https://saemobilus.sae.org/standards/j193981_202504-network-management)
   and [J1939-73](https://saemobilus.sae.org/standards/j1939-73_202609-application-layer-diagnostics).
   Obtain the applicable clauses before assigning normative timing and
   diagnostics expectations. Keep the original static configuration.
2. Add a controller application identity (NAME) and an address manager.
   Use the phase 4 dispatch pattern. Both a receiving [CanApp](../../src/rodas/applications/canapp/CanApp.cc)
   and the transport application register CAN. Move the registration to
   one owner and route claims, single frames and transport traffic to
   their respective handlers. Update receive filters and transmit IDs
   on address changes, including [J1939App](../../src/rodas/applications/canapp/J1939App.cc),
   which currently constructs its identifier at initialization.
   Exercise startup, conflicting preferred addresses, alternative selection
   and inability to claim. Define how a changed address invalidates
   outstanding transfers and stale peer mappings.
3. Extend [J1939TransportApp](../../src/rodas/applications/canapp/J1939TransportApp.cc)
   before adding diagnostic traffic. The original model rejected PDU2
   parameter group numbers and generated sequential bytes from a configured length.
   Accept application bytes, support broadcast PDU2 records and return
   the reassembled bytes. Preserve validation for addressed PDU1 records.
   Keep one active transfer per address pair. Report a busy result on
   overlapping submissions in this first model. The original transport
   stayed in `FINISHED` after one transfer. For periodic reports, return
   both peers to idle after completion or failure. Wait for any final
   acknowledgement transmission to finish, cancel stale timers and
   clear the old record and sequence state before admitting the next.
4. Add an active diagnostic trouble code report
   ([DM1, PGN 0xFECA](https://www.csselectronics.com/pages/j1939-73-dm1-diagnostic-message-dtc)).
   Supply one encoder's bytes to both paths. Replace the single-frame
   application's inherited payload generator for DM1. Use one CAN frame
   for up to eight bytes and broadcast transport for longer records.
   Decode the received application bytes after either path. Test one
   active fault and then two. Check lamp fields, code bytes, length and final
   padding against independent captures. Reuse the
   [Linux J1939 interface](https://docs.kernel.org/networking/j1939.html)
   for address and transport exchanges and verify diagnostic content
   separately.

**Acceptance.** Extend the original 180 ms run and four-frame brake
workload to cover address claiming, diagnostic cycles and reconnection.
Preconfigure the trailer and switch its controller on and off, leaving
the bus wiring fixed. Check two consecutive segmented DM1 broadcasts
with different contents at both listeners. Interrupt a third transfer
and confirm that a fresh one succeeds after reconnection. Send
a directed PDU1 record after reassignment and verify delivery to the
intended NAME at its new address. A different controller reusing the
old address must not accept the record. Measure time to first usable
address, lost transfers, diagnostic age and brake deadline misses.
Keep peer byte agreement separate from simulation timing.

## 9. Configuration and scenario import

**Deliverable — Recreate one hand-built vehicle and one driving encounter.**
Keep network configuration and traffic scenario import independently usable.

1. Follow the [existing Python importers](../../python/rodas/automotive/).
   DBC, FIBEX and a limited [LIN Description File reader](../../python/rodas/automotive/ldf.py)
   already exist. Extend LIN schedules when the diagnostic example needs
   them. Use [AUTOSAR System Template requirements](https://www.autosar.org/fileadmin/standards/R24-11/CP/AUTOSAR_CP_RS_SystemTemplate.pdf)
   to select a matching ARXML schema and one CAN cluster.
2. Resolve qualified references, ECU ports, frame identifiers, signal
   layouts and timing into the same inputs used by the hand-built
   example. Preserve units and source locations. Reject missing or
   ambiguous references. List unsupported constructs before generating
   files. Extend in order to SOME/IP services, Ethernet streams, VLANs,
   E2E mappings and SecOC configuration.
3. Pin an [ASAM OpenSCENARIO XML](https://www.asam.net/standards/detail/openscenario-xml/)
   version. Translate initial positions, timed speed changes, lane changes,
   distance triggers, trajectories and termination into SUMO inputs and
   scheduled actions. Start with one existing road network. Make ownership
   explicit when a scripted action and a live driving controller coexist.

**Acceptance.** Compare the imported and hand-built CAN bytes, senders
and release times. For the traffic scenario, compare actor trajectories,
trigger order and first control response within declared time and distance
tolerances. Reject a broken reference, unsupported trigger and incompatible
units with the original input location.

## 10. NR-V2X sidelink

**Deliverable — The same warning over two radios.** Start with autonomous
Mode 2 resource selection on a direct vehicle-to-vehicle link. Treat this
as a separate radio project with its own validation before comparing
driving outcomes.

1. Choose one release, numerology, bandwidth, resource pool and broadcast
   traffic pattern. Use the [3GPP V2X overview](https://www.etsi.org/deliver/etsi_TR/137900_137999/137985/18.00.00_60/tr_137985v180000p.pdf)
   for scope and pin [TS 38.214](https://www.etsi.org/deliver/etsi_ts/138200_138299/138214/18.06.00_60/ts_138214v180600p.pdf)
   and [TS 38.321](https://www.etsi.org/deliver/etsi_ts/138300_138399/138321/18.06.00_60/ts_138321v180600p.pdf)
   for physical-layer and medium-access procedures. Evaluate reusable
   OMNeT++ models against that scope before writing a new scheduler.
2. Isolate bearer selection from the [single-interface GeoNetworking model](../../src/rodas/networklayer/geonetworking/GeoNetworking.ned).
   Start with recorded application payloads. Validate slot timing,
   half-duplex constraints, sensing, selection, reservation and reselection
   using small deterministic resource grids. Fix random draws or compare
   against all allowed choices when more than one resource is valid.
   State the source and domain of any packet error model.
3. Add independent transmitters, hidden peers and persistent overlapping
   reservations. Check selected resources and reception outcomes against
   a separate reference. Then connect the same driving application to
   each radio, documenting bearer-specific encapsulation and load control.

**Acceptance.** Demonstrate both collision and collision-free traces.
With fixed mobility and offered traffic, compare delivery by distance,
consecutive losses, information age and deadline misses. Record actual
overlap and decode results separately. Then compare vehicle response
under closed-loop control with matched initial conditions. Report
sensitivity to channel assumptions and seeds.
A fixed-delay substitute can test integration only.

## Additional proposals

These projects can follow the relevant phase without delaying the first
five experiments. Each starts with one observable exchange.

| Extension | First implementation steps | Decisive check |
| --- | --- | --- |
| [ETSI TS 103 097 V2.2.1](https://www.etsi.org/deliver/etsi_ts/103000_103099/103097/02.02.01_60/ts_103097v020201p.pdf) | Add signed ITS messages with test credentials and a standard library. Start with fixed trust inputs, then add certificate lookup and verification queues. | Compare bytes, acceptance time and expired warnings with the unsigned run. Document the separate trust policy and credentials required. |
| Manoeuvre coordination | Extend the [two-car merge](../../examples/automotive/merge/README.md) with an experimental offer, reply, commitment, cancellation and timeout. Keep SUMO in control of right-of-way. | Lose the reply or cancel the offer. Check withdrawal and both vehicles' crossing times against the existing one-way policy. Pin a specification before assigning a standard message name. |
| Positioning uncertainty | Inject timestamped position bias, drift and outages into station fixes. Preserve a separate truth trajectory for scoring. | Measure incorrect lane assignments, geographic delivery errors and false crossing alarms under matched trajectories. |
| LIN diagnostics | Add scheduled request and response slots, addressing and segmented transport to the existing LIN body network. Connect one diagnostic gateway. | Lose a response segment and check timeout and return to the normal schedule alongside ordinary door traffic. |
| [ISO 15118-20](https://webstore.iec.ch/en/publication/26347) | Model one electric vehicle and charging station. Pin a supported session profile, negotiate charging limits and add controlled session termination. | Change the available power during a session. Compare agreed limits and recovery after an interrupted exchange. Separate electrical energy modelling from protocol timing. |
| [AUTOSAR Adaptive Platform](https://www.autosar.org/standards/adaptive-platform/) | Connect a simulated service lifecycle to SOME/IP discovery, then restart a provider with active subscriptions. | Record the last valid event, withdrawal, rediscovery and first fresh event after restart. |
| [DDS and RTPS](https://www.omg.org/spec/DDSI-RTPS/About-DDSI-RTPS) | Map one wheel topic to a writer and reader. Add discovery and compare best-effort and reliable delivery with the same SOME/IP workload. | Measure event age and missed transitions under matched loss and bounded histories. |
| [ASAM XCP](https://www.asam.net/fileadmin/Standards/MCD-1_XCP/ASAM_AE_MCD-1_XCP_BS_V1-5-0__Release_Presentation_1_.pdf) | Start with read-only measurement of simulated ECU variables over CAN, then vary acquisition rate and grouping. | Compare measurement completeness and control deadline misses for equal sample schedules. |
| SAE J1979 on-board diagnostics | Select an edition and one emissions parameter. Implement request, response and scaling on the existing ISO-TP path. | Compare decoded physical values against known inputs and report interference with concurrent diagnostic traffic. |
| Live external interfaces | Extend the [recorded virtual CAN comparison](../../examples/automotive/timing-transport.md) to an optional SocketCAN adapter. Add external SOME/IP and diagnostic peers, then packet replay and hardware-in-the-loop trials. | Match ordered wire bytes against deterministic replay. Report real-time overruns and clock alignment independently of simulated delay. |

## Three integrated showcases

The [software-defined vehicle comparison](../../examples/automotive/vehicle/)
now includes phases 1, 2, 4 and 5. It starts with an awake sender and
a sleeping brake receiver. The [timeline](../../examples/automotive/vehicle/timeline.csv)
distinguishes a budget overrun on the Ethernet path from one during
controller startup and retries. The next comparison would replace an edge
bus with phase 7 while holding release times and background traffic fixed.

| Showcase | Assemble in this order | What the reader should be able to trace |
| --- | --- | --- |
| **The software-defined vehicle** | Connect two zones with phase 1, add camera policing, wake the brake receiver and verify the command. Introduce the phase 7 edge network last. | Follow a numbered request from an awake sender through both buses and a congested switch to an initially sleeping receiver. Compare with the awake control. Identify the first stage responsible for a missed deadline. |
| **The cooperative urban intersection** | Keep the [Salzburg replay](../../showcases/wireless/itsg5/salzburg/paths.net.xml) as a control. Its two paths have no signal controller. Put phase 3 observers and phase 6 signs at a signalized SUMO intersection with pedestrian routes and priority requests. Introduce signed messages in a separate run. | Follow one hidden road user from first observation through verification, risk prediction and braking. Show the vehicle's position at the conflict point. |
| **The connected heavy-duty vehicle** | Start with phase 8 tractor and trailer, then add cooperative cruise control and a lead-vehicle warning. | Follow an address change and diagnostic transfer alongside the warning. Compare command age and minimum following distance with a run without the trailer event. |

For each showcase provide a network diagram, a short Qtenv recording,
a packet capture, a timeline linking packets to application decisions and
a reproducible comparison. Show a control with the same demand and fault
schedule before combining independent disturbances.

## Verification and delivery

### Reproduce the baseline

After [building the dependencies](../../README.md#build-on-linux), select
an INET installation in a fresh shell. The [extended build](../../README.md#extended-framework)
runs all four comparisons. Stock INET 4.8.0 covers the two wired runs.
Set `INET_ROOT` to your chosen checkout before running these commands
from the repository root. Repeat activation and compilation after
switching builds. Stop if either step fails.

```bash
(
    : "${INET_ROOT:?Set INET_ROOT to the prepared INET checkout}"
    source setenv || exit 1
    set -e
    make MODE=release -j4
    rodas --release --print-library
    python3 examples/automotive/check_communications.py --phase 4
    python3 examples/automotive/check_timing_transport.py
)
```

Check that the launcher selects `libRODAS_ext` for extended INET or
`libRODAS` for stock. With extended INET and SUMO, run the original
perception and E2E comparisons before changing their inputs.

```bash
(
    : "${INET_ROOT:?Set INET_ROOT to the prepared extended INET checkout}"
    source setenv || exit 1
    set -e
    python3 examples/automotive/check_communications.py --phase 1
    python3 examples/automotive/check_communications.py --phase 2
)
```

The phase numbers accepted by this existing script belong to the
[earlier experiments](../../examples/automotive/communications.md).
Give new comparisons descriptive names and separate output directories.

### Complete each phase

1. Pair the supported scope and reference vectors with the smallest
   runnable exchange. Add boundary fixtures, failure cases and the
   complete scenario in that order. Corrupt a copy of the observed trace
   or alter the stimulus to produce a known violation. Check that the
   unchanged assertion catches the wrong field, late delivery or wrong
   recipient, and passes again with the original input.
2. Run the affected [native fixtures](../../tests/README.md#native-fixtures)
   in debug and release using `tests/run-test`. Run the paired examples
   and `make check` with the applicable framework builds. Record framework
   revisions, simulation resolution, seeds, traffic step, dependencies,
   configuration and command lines. Preserve both the inputs and the
   observed outcomes, including runs where the proposed change has no
   benefit.
3. For each new or changed test or claim, follow the
   [independent review procedure](../../tests/quality/README.md#review-a-change)
   before committing or pushing. Review each final file separately,
   record its claims and review, regenerate with
   `python3 tests/quality/report.py --write` and run `make check-python`.
   Follow the [report publication rules](../../AGENTS.md#publishing-test-reports)
   for completed suite reviews. Keep generated runs under `out/`.
4. Publish the example's commands, captures and results with a statement
   of what remains unverified. Link the evidence from the relevant
   compatibility entry and user guide. Archive this plan when the phases
   have recorded outcomes or an explicit decision to defer them.
