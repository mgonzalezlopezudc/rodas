# How the automotive literature review was conducted

19 December 2026 · [Research review](README.md)

## 1. Establish what needs explaining

The literature search began with four observations in the
[automotive examples](../README.md). The original review used the integrated
INET checkout at `5b1f140f95` with local automotive extensions. The linked
RODAS examples give the current reproduction instructions.

| Observation in the examples | Question for the literature | Limit on the inference |
|---|---|---|
| A [brake command](../connected/) takes another 1.898 ms through the vehicle network, yet the same sample first shows deceleration | How have others separated controller timing from co-simulation timing? | One chosen event phase cannot establish delay insensitivity. |
| A [gateway outage](../gateway/) removes three updates while scheduled transmissions continue | What is known about freshness, overwriting and reaction time? | Counts of received slots cannot identify which sample was carried. |
| Both cars cross later for a [4 s merge target](../merge/) than with no cooperation | Have other studies identified conditions that make yielding counterproductive? | The 8 s target changes order but does not reduce the ramp car's crossing time against the control. |
| A [truck changes the simulated coverage map](../../../showcases/wireless/itsg5/coverage/) | Which measurements and propagation models make a useful benchmark? | The grid contains correlated power samples. It provides no packet or traffic effect estimate. |

Two topics address model fidelity, the amount of detail the simulation
retains. Topic 3 asks about errors when the same simplified model is used
throughout. Topic 16 asks whether changing models during a run can affect
the decision.
The four candidate papers are hypotheses to challenge against prior work.

## 2. Search for results that narrow the claims

This is a targeted narrative review using web searches of scholarly and
technical sources available on 19 December 2026. I looked for recent work
from 2024–2026 alongside older results that directly test each premise.
The table gives representative search terms for updating the review.

| Topics | Search concepts | Evidence sought |
|---|---|---|
| 1, 2 | Cross-vehicle loop delay, co-simulation timestep, CAN to FlexRay freshness, cause-effect chains, data refreshing | Measured timing, analytical definitions, loss from overwriting |
| 3, 16 | CAN transaction level modelling, physical layer abstraction, V2X region of interest, run-time model switching, decision validity | Accuracy against a reference, switching cost, decision disagreement |
| 4–6 | Real CAN traces and stuffing, zonal harness routing, ECU mapping, joint task and frame scheduling | Trace origin, synchronization assumptions, equal-resource comparisons |
| 7, 8, 10 | Packet inter-reception time, correlated loss and platooning, truck shadowing, mixed 802.11p and 802.11bd | Link measurements, fleet composition, format compatibility |
| 9, 15 | CAM generation and DCC, platoon gaps, collective perception object selection, value of information | Receiver outcomes, information omitted and radio budget |
| 11 | Unused merge gaps, mainline compliance, maneuver coordination, delay compensation | Trajectories, corridor experiments and control assumptions |
| 12–14 | Mixed fleet spillovers, signal advice, CACC string stability, stop-and-go field trials, emergency preemption recovery | Direct and indirect effects, observation windows and affected groups |

The chapters link to the supporting papers, reports, standards and local
implementations at the claims they support. Publisher abstracts and previews
support only statements visible there. An author manuscript and a publisher
record can describe the same work. A standard specifies behaviour, a field
study describes observed conditions and a simulated comparison depends on
its input models. I kept those evidence types separate.

## 3. Reassess the four proposed papers

The search found precedents for combined wireless and onboard delay,
repeated stale FlexRay values, unproductive gap creation and decision-based
model switching. The revised questions specify an alternative explanation
and a comparison that could disprove it. The [research priorities](README.md)
weigh closeness to prior work, how well the existing model isolates the
effect and what would be required to evaluate it independently.

## 4. Check the report and distinguish calculations from measurements

The calculations depend on when the traffic simulator accepts commands,
how long the actuator holds a speed limit, how often the sender can
generate a report and when the receiver discards it. Three independent arithmetic checks help reproduce the
figures and tables.

- Offsetting a pair of requests separated by 1,898 µs across 100,000
  evenly spaced phases in a 100 ms period separates their submissions
  at 1,898 phases under one consistent boundary convention. This checks
  the idealized sampler, independent of SUMO.
- At constant effective busy ratio 0.85 the calculated minimum generation
  interval is 644.74 ms. It equals the 600 ms expiry at about 0.8311.
- Reconstructing the Classical CAN bit sequence, CRC-15 and stuffing for
  the two DBC samples gives 170 and 176 µs including intermission. The
  eight-byte gateway fixture occupies 226 µs at the same bit rate.

The RODAS [braking](../connected/), [merge](../merge/),
[awareness](../awareness/) and [traffic signal](../../../showcases/wireless/itsg5/sumo/README.md#measured-trips-and-reproduction)
examples were rerun with the extended release build and OMNeT++ 6.5.0.
The driving scenarios used SUMO 1.25.0. These runs check the local
observations that motivate the questions. The proposed follow-up studies
and results attributed to external authors remain separate.
