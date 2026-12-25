# Automotive networks and cooperative driving research

**State of the art reviewed on 19 December 2026** · [Methods and review log](review-log.md) · [Local experiments](../README.md)

Two observations from RODAS motivate this review. A braking command
took an extra 1.898 ms inside a car, yet the traffic simulator recorded
the same speed curve. In a separate merge, a car slowed down to let
another enter first and **both cars arrived later**. Which part of the
model explains each result, and would it persist on another road?

Start with the [connected braking comparison](../connected/) and the
[two-car merge](../merge/) to reproduce the measurements. The 16 topics
below compare these and other local examples with field studies,
analytical results and simulations. Sections marked **Proposed test**
describe follow-up work. Their predictions remain open questions.

## Four proposed studies and the evidence they need

| Candidate | Closest challenge to the original claim | Recommendation |
|---|---|---|
| From Microseconds to Metres | [Deng et al.](https://doi.org/10.1109/TITS.2025.3598466) already combine internal and wireless delay with vehicle control. [Veins](https://www.ccs-labs.org/bib/sommer2011bidirectionally/sommer2011bidirectionally.pdf) identified synchronization granularity as a limitation. | **Lead with this study.** Identify when the preferred schedule changes solely because a command crosses a co-simulation boundary. Test whether the difference survives refinement. |
| Reliable but Obsolete | [Grenier et al.](https://nicolas.navet.eu/publi/FlexRay_RTaW.pdf) already distinguish repeated frames from updates. [Thiele et al.](https://link.springer.com/article/10.1007/s11241-015-9243-y) analyze gateway buffering. | **Separate states and events.** A consumer can have the correct current state while never seeing a required transition. Compare the same policies under both requirements. |
| The Cooperative Merging Paradox | The [FHWA I-66 study](https://highways.dot.gov/sites/fhwa.dot.gov/files/FHWA-HRT-21-050.pdf#page=59) reports that excessive gap creation can worsen traffic. | **Test why offers fail.** Separate radio staleness from junction priority. Only recommend withdrawal rules that transfer to a second road layout. |
| How Much Detail Is Enough? | [Karner et al.](https://past.date-conference.com/proceedings-archive/2010/DATE10/PDFFILES/05.4_4.PDF) switch FlexRay models within a frame. [Biglari and Denil](https://doi.org/10.1016/j.simpat.2026.103369) already use decision agreement for model switching. | **Start with fixed approximations.** Add runtime switching only after measuring which histories of congestion, pending commands and timers change policy selection. |

## Can a follower lose its speed target even if every packet arrives?

The [congestion study](awareness.md#9-when-congestion-control-interrupts-vehicle-following)
and the [loss study](radio.md#7-does-clustering-losses-change-control-at-the-same-delivery-rate)
can share a test. In the first, no update is generated before the
controller deadline. In the second, updates are sent and lost. Both
can leave a vehicle without a valid speed target. A packet delivery
percentage cannot distinguish the two causes.

![Calculated minimum generation interval for optional CAM feedback, showing the intersection with a 600 ms controller timeout](cam-interval.svg)

*Figure 1. With [generation feedback](../../../src/rodas/applications/its/CamService.cc)
enabled, a sustained effective channel busy ratio of 85% raises the
minimum interval between Cooperative Awareness Messages to about 645 ms. The
[cruise controller](../../../src/rodas/applications/its/sumo/CooperativeCruiseControl.cc)
withdraws a target by default when the position in the latest report is
600 ms old. The resulting 45 ms lapse is a prediction for these settings.
Feedback defaults to off. The effect on vehicle motion remains to be tested.*

First impose the interval on a lossless link. Then compare a faster sender
with selected losses that produce the same received update times. Finally,
enable live congestion feedback. If the first two cases change motion
differently, check generation timestamps and update contents before
attributing anything to packet loss. Observe target changes continuously.
The 100 ms traffic step in the example can hide a 45 ms withdrawal.

## Evidence and experiments for all 16 topics

Each link opens the relevant comparison, assumptions and proposed test.

| Topic | What the literature already covers | What to measure next |
|---|---|---|
| [1. Braking latency](timing.md#1-separate-scheduling-delays-from-co-simulation-timing) | Cross-vehicle delays and sampled simulation | Minimum gap and first actuation under independent clock changes |
| [2. Gateway freshness](timing.md#2-test-whether-a-fresh-state-can-hide-a-lost-event) | Data age, overwrite and reaction time | Required transitions missed despite correct final state |
| [3. Fixed model fidelity](fidelity.md#3-what-can-a-fixed-abstraction-leave-out) | Fast bus and radio abstractions | Cost of choosing the wrong policy under a cheaper model |
| [4. CAN payloads](vehicle.md#4-payload-dependent-can-bit-stuffing-and-dbc-signal-timing) | Measured stuffing and alternative encodings | Slot misses after preserving or shuffling the order of real samples |
| [5. Vehicle architecture](vehicle.md#5-distributed-domain-and-zonal-electricalelectronic-architectures) | Harness length and delay under zoning | Effects of physical layout and compute placement separately |
| [6. ECU and network schedules](vehicle.md#6-joint-scheduling-of-ecu-tasks-and-network-transmissions) | Joint optimization and release offsets | Additional gain over task phasing under unseen jitter |
| [7. Burst loss](radio.md#7-does-clustering-losses-change-control-at-the-same-delivery-rate) | Correlated outages and degraded platoon control | Target loss and spacing at identical delivery counts |
| [8. Truck obstruction](radio.md#8-when-does-a-passing-truck-delay-a-brake-warning) | Field attenuation and geometry-based propagation | Missed warning deadlines during a moving obstruction |
| [9. Congestion control](awareness.md#9-when-congestion-control-interrupts-vehicle-following) | Rate adaptation and platoon behaviour | Expiry caused by generation limits alone |
| [10. 802.11p and 802.11bd](radio.md#10-which-messages-should-stay-compatible-as-80211p-fleets-adopt-80211bd) | Mixed access and per-message format choices | Legacy warning reach and predecessor awareness by receiver type |
| [11. Cooperative merging](merge.md) | Gap rejection and the cost of excessive yielding | Delays from unused offers by junction type and information age |
| [12. Fleet penetration](traffic.md#12-how-many-vehicles-need-equipment-and-where) | Spillovers and vehicle clustering | Unequipped drivers' stops by fleet order and demand |
| [13. Phantom jams](traffic.md#13-when-can-cooperative-cruise-control-damp-a-phantom-jam) | Track and motorway damping, platoon stability | Disturbance amplification while reports expire |
| [14. Signal priority](traffic.md#14-who-pays-for-emergency-priority-and-when-do-queues-recover) | Preemption and recovery strategies | Worst-served approach and queue recovery after repeated calls |
| [15. Collective perception](awareness.md#15-which-objects-to-report-under-congestion) | Ranking, prediction and value per bit | Pedestrians never detected after a lost first report |
| [16. Adaptive fidelity](fidelity.md#16-what-changes-during-a-switch) | Dynamic detail and validity regions | First decisions after switching with and without history transfer |

## What should be built first?

1. **Instrument the existing cases.** Record production, admission,
   transmission, reception, expiry, command submission and first motion
   with the same event identity. Include missing deliveries and withdrawals.
   Use [timing](timing.md) and [congestion](awareness.md) to check that the
   instrumentation can distinguish the causes above.
2. **Choose a control that can overturn each explanation.** Start the
   [merge comparison](merge.md) with ideal information and the [gateway
   comparison](timing.md) with explicit sequence numbers. Neither requires
   a full zonal architecture.
3. **Reserve independent scenarios for confirmation.** Pair treatments by
   arrival pattern, route, external interference and event timing. Use
   independent traffic encounters or runs for uncertainty. Packets, map
   cells and repeated samples within one run share causes. Select practical
   margins before comparing policies, size repetitions from pilot variation
   and report unresolved effects. Use field observations to check the model
   before extending conclusions to deployed vehicles.

Detailed CPU scheduling, new topologies, calibrated obstruction and
sensor models, and transfer between running models each add distinct
validation work. They become justified when the simpler controls identify
an effect that depends on them.
