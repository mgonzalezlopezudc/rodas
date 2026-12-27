# A textbook on automotive and vehicular communications with RODAS

**Documentation plan · 27 December 2026**

The seven parts are implemented locally. Start with the
[book contents](../../doc/index.rst) or read the
[edition checks and limitations](#edition-checks-and-limitations).
The plan below records the design and the steps used to carry it out.

Build a seven-part book around one question. **How does a message change
what a vehicle does?** Follow a braking warning from the car ahead, across
the radio and through the following car's electronics, to the first
measurable change in speed. Then give the reader the tools to design a
different car, investigate a result and judge how much confidence to
place in the model.

Start by connecting the existing braking lesson to the saved timing
study. The reader already knows how a 2.66 ms difference at the actuator
can move the first lower speed sample by 100 ms. Now ask **how often
that happens**. This short extension tests the proposed teaching method,
navigation and handling of evidence before expanding the rest of the book.

Use the [reading order](#the-reading-order) to see where each source
belongs. Jump to the [implementation steps](#implementation-steps) for
the delivery sequence and completion checks.

## Reader and starting point

Assume a working knowledge of digital communications, network protocols,
OMNeT++ and INET. Introduce automotive electronics, vehicle networking,
road traffic and Eclipse SUMO from first principles. Explain why a car
needs a particular mechanism before introducing its protocol name.
Provide enough information to solve each worked example on paper.
Running RODAS should let the reader test the explanation.

The starting point is revision `11c27e61cadb` plus the local course
rewrite of the [contents](../../doc/index.rst), [11 user chapters](../../doc/src/users-guide/)
and [32 showcase pages](../../showcases/). Those pages include 28
practical lessons and four collection introductions. The chapter numbers
below are a proposed reading order. Retain the existing page paths,
section anchors, figures, downloads and links from outside the manual.

## The reading order

| Part | Material | What the reader should be able to do by the end |
| --- | --- | --- |
| Preface | How to use this book | Choose a build, run a first example and locate a measurement. |
| I. Inside the vehicle | Chapters 1–8 | Explain where an onboard command spends its time. |
| II. On the road | Chapters 9–11 | Follow a radio message to a traffic response and choose a control run. |
| III. Experiments in automotive communications | 28 labs in 32 existing pages | Reconstruct an event from traces and explain an unexpected result. |
| IV. Designing connected vehicles | Chapters 12–19 | Assemble and compare vehicle architectures. |
| V. From simulations to research | Chapters 20–27 | Design, analyze and reproduce a defensible experiment. |
| VI. Inside the simulator | Chapters 28–33 | Locate the event, state and module responsible for a decision. |
| VII. Can we trust the simulation? | Chapters 34–41 | Evaluate an implementation claim and explain its limits. |
| Appendices | Glossary, model and configuration references, evidence and history | Look up a term, parameter, source or compatibility constraint. |

Keep the labs outside the chapter numbering. Readers can work through
them in order or visit one when a chapter raises a practical question.
Adding a lab should leave every chapter number unchanged.

### Preface and Parts I–III · Learn by following a message

Use the [installation instructions](../../README.md) and
[compatibility table](../../COMPATIBILITY.md) as the authoritative setup
sources. Give readers three starting choices on the landing page. Read
the worked examples without installing anything, run the first CAN
example with stock INET, or prepare the extended build for the full radio
comparisons. State the required build and any SUMO or visualization
requirements at the start of each practical exercise.

Keep the existing sequence and add explicit paths from theory to practice.

| Chapters | First practical task | Where it leads |
| --- | --- | --- |
| 1–2. Vehicle electronics and LIN | Predict when a door switch can answer the next poll. | Encode the value in Chapters 12–13. |
| 3–4. CAN and measuring delay | Reconcile queue time, arbitration losses and completed frames in the [CAN labs](../../showcases/can/index.rst). | Follow the receiver's filter in Chapters 29 and 36. |
| 5. FlexRay | Predict which sample survives a buffer update in the [workload lab](../../showcases/flexray/workloads/doc/index.rst). | Design a gateway in Chapter 14 and inspect slot assembly in Chapter 30. |
| 6–7. Ethernet and SOME/IP | Find why all 13 wheel samples can arrive late in the [scheduled Ethernet lab](../../showcases/automotive/communications/doc/ethernet.rst). | Compare layouts and service availability in Chapters 16 and 19. |
| 8–9. Command path and traffic steps | Match one actuator event to the [first speed sample](../../doc/src/users-guide/ch-automotive-platform.rst). | Vary the incident time in Chapter 21. |
| 10–11. ITS-G5 and cooperative driving | Distinguish relaying a warning, accepting it and acting on it in the [road studies](../../showcases/wireless/itsg5/doc/road-studies.rst). | Investigate response policies in Chapters 17–18 and 23–26. |

In Part III keep the progression through the five communication
experiments, CAN, FlexRay, SUMO, ITS-G5, Salzburg and the motorway.
Use the final motorway exercise to ask the reader to design an onboard
path for a received warning. Chapter 12 starts by specifying what a
receiver must be able to recover from the bytes.

### Part IV · Designing connected vehicles

Use the [automotive examples](../../examples/automotive/README.md) as
a workbook. Carry the design of the rear car forward, while identifying
each separate simulation and its inputs. The design exercises can share
a question even when their executable networks differ.

| Chapter | Worked example and source | Reader's task |
| --- | --- | --- |
| 12. Representing physical signals | Decode [a speedometer reading](../../examples/automotive/signals/README.md), then follow [changing values](../../examples/automotive/signals/dynamic.md). | Recover 123.4 km/h from `d2 04`. Predict what a byte-order error would display. |
| 13. Describing vehicle networks | Compare [CAN signal definitions](../../examples/automotive/signals/), [LIN schedules](../../examples/automotive/lin/README.md) and [FlexRay schedule import](../../examples/automotive/fibex/README.md). | Identify which fields in DBC, LDF and FIBEX describe a value, a publisher or a transmission opportunity. Mark unsupported features. |
| 14. Building gateways | Trace a command through [routing rules](../../examples/automotive/gateway/routing.md) and [cycle changes](../../examples/automotive/gateway/cycles.md). | Predict which two updates reach Ethernet and which survives in the FlexRay buffer. |
| 15. Scheduling vehicle computers | Compare [preemptive and nonpreemptive execution](../../examples/automotive/ecu/README.md). | Draw the processor timeline and distinguish a computation deadline from delivery at the output. |
| 16. Choosing an electronic architecture | Compare distributed, domain and zonal layouts in the [platform benchmark](../../examples/automotive/platform/README.md). | Draw the actuator and monitor paths. Use the [visualizers](../../examples/automotive/visualization.md) to locate the first divergence. |
| 17. Connecting vehicles to infrastructure | Follow a lane map, a signal indication and [competing priority requests](../../examples/automotive/communications.md). | Match a request to a vehicle and intersection, then compute the change in each ambulance's journey. |
| 18. Cooperative driving | Compare [overlapping hazards](../../examples/automotive/connected/multi-event.md), [traffic awareness](../../examples/automotive/awareness/README.md) and [merging](../../examples/automotive/merge/README.md). | Explain which speed target survives a cancellation and who gains or loses time at a merge. |
| 19. Designing for failure | Combine lessons from [service discovery](../../examples/automotive/someip/README.md), [gateway outages](../../examples/automotive/gateway/README.md) and [timing and transport](../../examples/automotive/timing-transport.md). | Design observations that distinguish missing, stale, corrupted and late data. Identify faults shared by two redundant paths. |

**Part assignment.** Give the rear car a sensor, a processor, a gateway
and an actuator. Ask students to sketch a topology, specify a delay
budget and select one baseline and two fault cases from the existing
examples. Require a prediction for every observation point. If they
propose a new combination of modules, label it as a design exercise
until a runnable configuration has been checked.

### Part V · From simulations to research

Start each chapter with a decision that one successful run cannot settle.
Introduce the experimental variable, controls and comparison unit before
showing a plot. For each study, offer a short exercise with the saved data
and a separate procedure for reproducing the simulation.

| Chapter | Material to integrate | Analysis to teach |
| --- | --- | --- |
| 20. Designing an experiment | [Research questions](../../examples/automotive/research/README.md) and [review log](../../examples/automotive/research/review-log.md) | State a falsifiable prediction. Choose a response variable, control and matched pair. Distinguish a proposed test from a completed study. |
| 21. When time resolution matters | [Incident phase sweep](../../examples/automotive/platform/phase-study.md) | Derive the boundary effect below. Compare frequency, magnitude and mean across six traffic steps. |
| 22. From latency to distance | [Braking](../../examples/automotive/platform/braking.md) and [clearance](../../examples/automotive/platform/clearance.md) | Calculate vehicle displacement and bumper clearance separately. Account for the intervening car and runs that never reach zero speed. |
| 23. Communicating under adverse conditions | [Repetition](../../examples/automotive/platform/resilience.md) and [processor contention](../../examples/automotive/platform/queueing.md) | Separate missing warnings, delays among survivors and commands delayed after reception. |
| 24. Adapting to congestion | [Adaptive spacing](../../examples/automotive/platform/adaptive.md), [burst timing](../../examples/automotive/platform/onset.md) and [local sensing](../../examples/automotive/platform/localbusy.md) | Determine what the sender knew before deciding to repeat. Compare false alerts and missed opportunities. |
| 25. Predicting urgency | [Stopping margin](../../examples/automotive/platform/risk.md) and [braking capability](../../examples/automotive/platform/capability.md) | Compare a decision using available observations with one using known simulated limits. Identify the effect of estimation error. |
| 26. Scheduling against deadlines | [Deadline policies](../../examples/automotive/platform/deadline.md) | Separate calibration from evaluation. Compare policies on the same episodes, including an outcome that falls short of its target. |
| 27. Conducting a reproducible study | [Campaign guide](../../examples/automotive/platform/consolidation.md) and [runner](../../examples/automotive/platform/experiments.py) | Record versions and seeds, estimate storage, resume an interrupted run and explain a discrepancy with a reference table. |

Finish with a choice of research projects from the existing survey.
For example, ask whether a follower can lose its speed target even if
every generated packet arrives. Have the reader distinguish suppressed
generation from loss on the radio. Keep literature findings, predictions
and measured RODAS outcomes visibly separate. Preserve the survey date.

#### Pilot chapter 21 · How often does a missed traffic update matter?

1. **Recall the observation.** In the late comparison, the front car sends
   at 898 ms. The distributed actuator receives the command at 899.486 ms
   and the domain actuator at 902.146 ms. Mark the 900 ms traffic update
   between them. The first lower speed samples are 1,000 and 1,100 ms.
2. **Ask for a prediction.** Move the warning to 895 ms and then 899 ms.
   Have readers mark which commands reach the next submission opportunity.
   Reveal the [boundary cases](../../examples/automotive/platform/phase-study.md)
   only after they have placed their marks. Both layouts catch the update
   at 895 ms and both miss it at 899 ms.
3. **Expand the comparison.** Pair rows in [phase.csv](../../examples/automotive/platform/phase.csv)
   by incident time and step size. Within each pair subtract distributed
   `reaction_ms` from domain `reaction_ms`. A positive difference means
   the domain car first slowed later. Repeat separately for the zonal car.
4. **Read the figure.** Reuse the [phase plot](../../examples/automotive/platform/phase.png).
   Explain the 5 ms periodicity in the actuator panel before asking why
   the bands in the speed panel depend on traffic step size.
5. **Reconcile the statistics.** Compare the calculation with the saved
   [summary](../../examples/automotive/platform/comparison.csv).

| SUMO step | Domain later out of 100 offsets | Same first sample | Mean extra time | Maximum extra time |
| ---: | ---: | ---: | ---: | ---: |
| 1 ms | 100 | 0 | 3 ms | 5 ms |
| 5 ms | 60 | 40 | 3 ms | 5 ms |
| 10 ms | 30 | 70 | 3 ms | 10 ms |
| 20 ms | 15 | 85 | 3 ms | 20 ms |
| 50 ms | 6 | 94 | 3 ms | 50 ms |
| 100 ms | 3 | 97 | 3 ms | 100 ms |

**Worked exercise.** How can the 20 ms and 100 ms rows have the same
mean? In the first, 15 offsets add 20 ms each. In the second, three
offsets add 100 ms each. Both contribute 300 ms over 100 offsets. A
reader choosing a simulation step from the mean alone would miss the
change in the frequency and severity of delays.

**Limit of the result.** These are 100 selected incident times, with
fixed seeds and a particular FlexRay cycle. Three out of 100 describes
this sweep. It gives no estimate of the probability of a delayed response
in road traffic. The later short-gap studies also change the behavior
of the middle car. Introduce that change before comparing trajectories.

**Reproduction boundary.** The saved sweep uses a 1.15 s horizon. The
introductory six-run lesson uses 1.2 s. A local extended-build run of the
default 2 s `Domain` configuration stopped in `BrakeCanApp` at 1.81 s
when the warning expired. Recheck that case on the revision used for the
book. Keep onset observations separate from expiry and sustained braking
until the longer runs have completed successfully. Track any simulator
repair separately from the documentation work.

### Part VI · Inside the simulator

Keep the existing developer chapter URLs. Use the [design notes](../../doc/project/design/)
to explain the decisions behind the code. Draw one sequence diagram
per difficult event path. Label the module that owns each state change,
the time it occurs and the signal or trace that lets a reader observe it.

| Chapter | Source and approach | Question the reader must answer |
| --- | --- | --- |
| 28. Translating a protocol into a model | New opening chapter using the [CAN model architecture](../../doc/project/design/can-model-architecture.md) and [module anatomy](../../doc/project/design/can-anatomy.md). Separate configuration, state, timers and event ownership. | Which decisions need individual simulation events, and which details can be calculated when an event occurs? |
| 29. CAN and ISO-TP | Expand the [CAN developer chapter](../../doc/src/developers-guide/ch-can.rst) around the queue, controller, bus, acceptance filter and reassembly path. | How can a valid frame be acknowledged yet never reach the application? |
| 30. FlexRay | Connect the [developer chapter](../../doc/src/developers-guide/ch-flexray.rst) to the [controller design](../../doc/project/design/flexray-model-architecture.md) and [module anatomy](../../doc/project/design/flexray-anatomy.md). | Why does the controller still send sample 41 when the host wrote 42 before the first bit went out? |
| 31. Gateways, processors and services | Rework [automotive extensions](../../doc/src/developers-guide/ch-automotive-extensions.rst) around command conversion. Retain the LIN, SOME/IP, file import and visualization sections. | Which identifiers survive a gateway crossing, and how should a visualizer match the copies? |
| 32. Coupling traffic and network events | Pair the [SUMO chapter](../../doc/src/developers-guide/ch-sumo.rst) with its [architecture](../../doc/project/design/sumo-model-architecture.md) and [module anatomy](../../doc/project/design/sumo-anatomy.md). | Which snapshot can first reflect a request issued while an update notification is being handled? |
| 33. Vehicular radio services | Connect the [ITS-G5 chapter](../../doc/src/developers-guide/ch-its-g5.rst), [stack design](../../doc/project/design/its-g5-model-architecture.md), [module anatomy](../../doc/project/design/its-g5-anatomy.md) and [road user messages](../../doc/project/design/its-g5-vam.md). | Did a radio repeat a frame, a relay forward a packet or a service submit another warning? |

For each chapter, start with an observation from an earlier lab. Point
to the relevant NED declaration, then the code that handles the event.
Ask the reader to vary one supported parameter, predict the changed
trace and identify one behavior that should remain unchanged. End with
the evidence that would expose a faulty implementation. This prepares
the reader for Part VII without requiring a source change.

### Part VII · Can we trust the simulation?

Use one small CAN example throughout the opening chapters. Two valid
frames reach a single receiver. Both receive acknowledgements, but only
one reaches the application. Ask which observations distinguish filtering
from loss. Later chapters revisit this question with clocks, faults and
independent peers.

| Chapter | Lesson | Evidence or exercise |
| --- | --- | --- |
| 34. What does correctness mean? | Distinguish implementing a rule, meeting a standard's requirements and representing a physical system well enough for a study. | Classify three conclusions from the braking example and identify what evidence each would need. |
| 35. Reading a protocol specification | Find the applicable edition, role, preconditions, requirement and exceptions. | Follow one row of the [CAN evidence map](../../doc/project/evidence/model/can/conformance.md) to its supporting observation. |
| 36. Designing a meaningful test | Retain [How RODAS verifies its models](../../doc/project/guide/test-management.md) at its existing address. Teach stimulus, observation, failure condition and limits. | Follow `0x205` and `0x305` through the [acceptance filter fixture](../../tests/protocol/can/Iso11898AcceptanceFilter.test). |
| 37. Detecting misleading results | Show how a test can succeed while a relevant behavior remains unobserved. | On paper, remove the receiver-side observation. Describe two implementations that now produce the same verdict. |
| 38. Testing timing and concurrency | Compare events just before, at and just after a boundary. | Use the [FlexRay checks](../../doc/project/evidence/protocol/flexray/checks.md) and SUMO step example to identify the clock, event order and time resolution. |
| 39. Establishing model fidelity | Compare an analytical prediction, a replay and an exchange with an independent implementation. | Use [FlexRay results](../../doc/project/evidence/model/flexray/results.md) and [ITS-G5 interoperability](../../tests/protocol/itsg5/vanetza-interoperability.md). State what each comparison can establish. |
| 40. Stating model limitations | Connect an abstraction to the decision it could change. | Compare the [FlexRay model notes](../../doc/project/evidence/model/flexray/notes.md) with the [research questions on fidelity](../../examples/automotive/research/fidelity.md). Propose a discriminating measurement. |
| 41. Reproducing and reviewing evidence | Read a result in the context of its inputs, review date and covered behavior. | Start with [test status](../../tests/STATUS.md), follow the [claim register](../../tests/quality/claims.csv) and [review reports](../../tests/reports/README.md), then write a bounded conclusion. |

**Final assignment.** Give the reader an apparently successful radio
delivery and an unchanged rear-car speed. Ask for the shortest set of
observations that could distinguish application rejection, a missing
onboard command, a missed traffic step and an already binding traffic
constraint. Have them design a control run for their preferred explanation
and name one conclusion that would remain unjustified.

### Appendices and topic navigation

| Reference | Integration decision |
| --- | --- |
| Glossary | Add one alphabetical Sphinx glossary. Define each term in context on first use. Link terms such as signal, frame, slot, action, movement, clearance and age of information to the chapter that demonstrates them. |
| Model and configuration lookup | Index the example directories, configuration names, units, build requirements, input files, signals and exported results. Link to the owning source for defaults. |
| API | Retain the generated NED, message and C++ references. Add links from worked traces to the particular module, message or method. Keep the generation instructions in the [documentation guide](../../doc/README.md). |
| Evidence | Keep the [standards and evidence records](../../doc/project/evidence/), review registers and dated reports in place. Explain how to read one entry, then link to the complete record. |
| Compatibility and history | Link [build compatibility](../../COMPATIBILITY.md), [migration notes](../../doc/src/migration-guide/development/) and [release fragments](../../doc/whatsnew/). Date older implementation summaries and distinguish the original INET branch from standalone RODAS. |
| Reproducing media | Link capture instructions, map generation and replay tools from the figure or lab that uses them. Keep asset provenance and production instructions beside the assets. |

Provide a topic index alongside sequential navigation. A reader interested
in CAN should be able to take the following route without reading every
chapter. Each destination should offer a return link to the topic index.

```mermaid
flowchart TD
    A["3–4 · Predict arbitration and measure waiting"] --> B["CAN labs · Inspect the wire and the receiving application"]
    B --> C["14 · Route a command through a gateway"]
    C --> D["21 · Vary the warning time"]
    D --> E["29 · Locate the receiver's decision in the code"]
    E --> F["35–37 · Check the requirement and its evidence"]
    F --> G["Reference · Module parameters, signals and source"]
```

Add equivalent routes for FlexRay, Ethernet and services, SUMO, and
ITS-G5. Keep the sidebar organized by part. Use ordinary links for the
topic routes so each page has one position in the main reading order.

## Image generation prompts

For every generated image in the book, store the **full, detailed text
prompt exactly as submitted** in the same directory as the image. Save
and version the image and its prompt together. Follow the existing
convention of pairing [can.webp](../../doc/src/users-guide/figures/landscapes/can.webp)
with [can.prompt.txt](../../doc/src/users-guide/figures/landscapes/can.prompt.txt).

For an image created in several passes, preserve the original prompt
and every edit prompt in order. Identify the input images and the output
of each pass. Related variants can share a prompt file in their directory
if it explicitly maps each filename to the prompts that produced it, as
in the [day and night illustrations](../../doc/src/rodas-coast-prompts.md).

## Implementation steps

The stages below are ordered for delivery. Each should leave a readable
manual, including when later chapters are still unwritten.

### 1. Inventory the current book and record the baseline

- [x] Record the source revision and local changes, including the course
  rewrite. Build the current manual with `python doc/build.py --preview`
  in the [documentation environment](../../doc/README.md).
- [x] Save the rendered page paths, section IDs, next and previous links,
  media sources and downloads under `out/` for comparison. Record the
  existing desktop and mobile layouts.
- [x] Inventory generated images and their adjacent prompt files. Flag
  missing originals and recover them from generation records where available.
- [x] Map every user and developer chapter, showcase page, example guide,
  design note, migration note and evidence collection to a chapter,
  appendix or source link. Include the Markdown guides alongside the
  showcases. Identify overlapping explanations and select one home for
  each procedure, figure and data table.
- [x] Check the installation paths and the first CAN run with stock INET.
  Identify which follow-up experiments require the extended build.

**Completion check.** Every source has a destination and an owner. The
baseline can detect a lost anchor even when no internal page links to it.

### 2. Establish the book structure and build a local pilot

- [x] Extend the staging list in [doc/build.py](../../doc/build.py) for
  proposed `doc/src/design-guide/`, `research-guide/`, `verification-guide/`
  and `reference/` directories as each gains content. Keep the existing
  user and developer directories. Add part captions to the Sphinx contents
  in [doc/index.rst](../../doc/index.rst). Include only finished pages.
- [x] Keep setup, compatibility and test management in their existing
  Markdown sources. Preserve the staged path
  `developers-guide/ch-test-management.html` when placing it in Part VII.
  Cross-link to existing runnable guides for exact commands. Write the
  new teaching narrative in the book's chapter sources.
- [x] Add the first glossary entries and one CAN topic route. Use the
  existing Furo layout and typography. Make the numbered title visible
  in navigation without changing the source filename or section IDs.
- [x] Write the Chapter 21 pilot. Link it from Chapters 8 and 9 and back
  to both. Stage the existing phase plot from its source directory and
  preserve the data links. Include the worked calculation and a new
  question about a different incident time.
- [x] Check [Sphinx configuration](../../doc/conf.py) before incorporating
  repository Markdown. The current build excludes showcase Markdown and
  has no Mermaid extension. For diagrams used in the manual, reuse a
  rendered asset or export a checked SVG with readable labels and alt
  text. Verify relative image paths in the staged site.

**Completion check.** A reader can reach the pilot from the introductory
experiment, compute the result from the supplied data, inspect the figure
and return to the course without encountering a placeholder.

### 3. Complete the practical design sequence

- [x] Write Chapters 12–15 in dependency order. Begin with a physical
  value, follow its bytes onto a bus, trace them through a gateway and
  schedule the receiving task. Use one annotated signal layout, one
  gateway diagram and one processor timeline.
- [x] Write Chapters 16–19. Compare the three layouts with a common legend.
  Draw the monitor branch separately from the actuator path. Show how
  junction decisions and competing requests change the experiment.
- [x] For each chapter, give an entry configuration, a prediction,
  an observation point, a controlled change and a worked answer. Link
  the equivalent showcase and the exact configuration in the repository.
- [x] Run the chapter's baseline and changed case in separate output
  directories. Check identifiers, units, timestamps and counts against
  the prose. Distinguish illustrative values from recorded samples.

**Completion check.** A reader can carry out the Part IV assignment
using only the chapter text, linked files and documented dependencies.

### 4. Turn the studies into a research course

- [x] Write Chapter 20 and place the pilot after it. Use a single
  definition of incident time, release, receipt, actuation, first speed
  change and clearance across the chapters.
- [x] Complete Chapters 22–26. For each comparison, specify what stays
  fixed, what changes, how runs are paired, what constitutes failure,
  which observations are excluded and why. Include unsuccessful policies.
- [x] Recompute the quantities shown from the saved tables. Annotate
  every figure with units, populations, timing windows and panel labels.
  State when a scenario changes, especially the middle car's behavior.
- [x] Write Chapter 27. Demonstrate a small rerun, a comparison with a
  reference table and recovery from an interrupted run. Keep the full
  campaign optional for students. Record exactly which configurations
  and artifacts were reproduced for the edition.
- [x] End with research exercises that separate existing results from
  open hypotheses and explain what further evidence could settle them.

**Completion check.** A reader can derive a published result from a
table, reproduce a bounded comparison and explain why it might change
under another set of inputs.

### 5. Integrate the developer guide and design records

- [x] Write Chapter 28 first. Select one frame and identify the data,
  state, time and ownership at each boundary.
- [x] Revise the five existing developer chapters in the order shown
  above. Compare each architectural explanation with the current NED,
  message declarations and C++ handlers. Reconcile any disagreement
  with older design notes and retain their historical context.
- [x] Mark the events in a trace that correspond to each diagram.
  Include a parameter change and expected observation in each chapter.
  Connect each trace to the appropriate generated API entries.
- [x] Return to the earlier user chapters and labs. Add a short link
  at the decision point where the implementation answers a new question.

**Completion check.** A reader can trace a surprising observation to
the responsible module, locate the parameter controlling it and verify
the predicted effect of a change.

### 6. Build the verification sequence and reference pages

- [x] Use the two-frame CAN example to write Chapters 34–37. Establish
  the requirement and expected observation before revealing the verdict.
  Use the existing test management chapter as Chapter 36.
- [x] For Chapters 38–41, add a boundary timeline, an independent
  comparison, a documented abstraction and a worked evidence review.
  Preserve the source revision and scope of each historical result.
- [x] Keep exercises about removing assertions or changing stimuli on
  paper. If a separate implementation task changes a test or its claims,
  follow the [project review workflow](../../tests/quality/README.md#review-a-change).
- [x] Complete the glossary, configuration lookup, topic routes and
  appendix links. Add a route from every part back to its prerequisites.

**Completion check.** A reader can find a claim, see the observable
behavior that supports it, identify an alternative explanation and
state the limits of the verdict.

### 7. Check the book as a whole

- [x] Read the sequential path from the preface through Chapter 41.
  Check first uses of terms, examples that change assumptions, duplicated
  passages, figure callouts and transitions. Follow every topic route
  independently, starting from a search result midway through the book.
- [x] Run a clean Sphinx build with warnings treated as errors. Compare
  rendered paths and anchors with the baseline. Verify links, downloads,
  videos, diagram labels, mathematical notation, tables and code blocks.
  Check desktop and phone layouts in light and dark themes.
- [x] Verify that every generated image has its complete prompt history
  beside it in the source tree, including each edited or alternate version.
- [x] Run `make docs` with the [documented dependencies](../../doc/README.md).
  Inspect warnings and verify the referenced API entries, diagrams and
  search results. The incremental preview omits the generated APIs.
- [x] Stage the full site locally with `python3 doc/stage_pages.py`
  followed by a fresh destination path. Serve it over HTTP and repeat
  navigation checks from nested pages. Confirm that published pages
  require neither `audit/` nor `out/` for navigation or evidence.
- [x] Record the revision, build modes, tools, scenarios exercised,
  results reproduced from data, simulations rerun and unresolved issues.
  Keep source publication and deployment as separate release actions.

**Completion check.** Every part can be read in sequence, every original
URL still resolves, and the final record distinguishes inspected sources,
recomputed results, fresh runs and unresolved limitations.

## Edition checks and limitations

The 27 December 2026 edition uses RODAS `11c27e61cadb` plus local
documentation changes. The first 52 pages included the rewritten user
guide and labs. The expanded manual has 81 pages, including 41 numbered
chapters, 28 labs, four lab introductions, setup and reference material.
The [topic routes](../../doc/src/reference/topics.rst) connect the parts.
The [source guide](../../doc/src/reference/sources.rst) explains the
limits of earlier evidence.

### What was rerun

The simulations used existing Linux release builds with OMNeT++ 6.5.0,
stock INET 4.8.0 or extended INET at base `413f502e0d` with prepared tree
`a89dc9f21ee31a6dc6c08a23764506a74545fb8c`, and SUMO 1.25.0.
These checks do not establish debug parity. Run 0 was used for the
individual comparisons. The sweep used its own full range.

| Lesson | Fresh observation |
| --- | --- |
| Preface, stock CAN | The bus received 30 frames. Each application received 20. The powertrain, body and diagnostic controllers lost 0, 10 and 20 arbitrations. |
| 12–13, stock | Both speed byte orders appeared in the captures. The nominal and missing-response LIN cases produced five headers each, with four and two valid frames. |
| 14–15, stock | The gateway forwarded four frames in Routes and three in GatewayQueue, which dropped one. Processor completion at 4 or 8 ms led to output at 4.5 or 8.5 ms. |
| 16, extended | DistributedLate and DomainLate reached 1.2 s. The actuator times were 899.486334 and 902.146075 ms, followed by lower speed samples at 1.0 and 1.1 s. |
| 17, extended | DemandFixed and DemandRequests changed arrival from 35.6 to 20.6 s on one approach and from 22.1 to 37.4 s on the other. |
| 18, extended | MultiEvent and MultiCancelLatest reached 1.5 s. The respective actuator updates at 1.312146 and 1.412146 s retained deadlines of 2.210 and 1.810 s. |
| 19, stock | Echo recorded two replies and no timeout. NoReply recorded two timeouts and no reply. |
| 21 and 27, extended | An interruption after 45 seconds left four complete batches. Resume scheduled 98 more. Validation covered 600 matched triplets and 12 controls. Both tables and the plot matched the saved files byte for byte. |
| 29–30, extended | Filtering changed application counts from 190 to 20 with 190 lower observations in both cases. The FlexRay phase change selected versions 7 and 6 at 30.208 ms. |

**Warning expiry remains unresolved.** Longer runs stopped in
`BrakeCanApp` with a null component error at 1.810 s for Domain and
MultiCancelLatest, 1.898 s for both late layouts and 2.210 s for
MultiEvent. The short comparisons measure onset and cancellation.
They do not reproduce the later release or minimum speed. Leave the
simulator repair and validation of longer runs to a separate change.

### What was checked from saved evidence

The phase calculation used all 100 offsets at each of six traffic steps.
The later studies used their saved data for the clearance example,
repetition and processor counts, paired changes in contact, airtime and
deadline comparisons. The full set of later campaigns was not rerun.
The developer chapters distinguish predictions for gateway, SUMO and
radio parameter changes from measured comparisons. Part VII uses existing
fixtures and dated reviews. Its hypothetical changes to probes, peers and
timing are paper exercises.

### Book and build checks

The documentation environment used Sphinx 9.2.0 with Furo 2025.12.19,
Doxygen 1.15.0 and Graphviz 14.1.2. The incremental preview and clean
Sphinx build ran with warnings treated as errors. The full build used
`make docs` with stock INET. The NED generator needs a temporary workspace
outside the repository. After the last lab and figure edits a clean manual
build refreshed the pages alongside the generated references.

Doxygen reported five warnings in unchanged sources. Four concern the
CAM and DENM constructors and two CAN signal methods whose declarations
Doxygen could not resolve. The fifth concerns the undocumented `expiry`
parameter of `requestTrafficLightPhase`. All 15 linked API pages and their
local assets were present. No source was published.

All 11 chapter landscapes have adjacent prompt files. The two cover
variants share a three-pass prompt history. No new artwork was generated.
The eight study and design plots reuse the examples' original PNG files
and open at full resolution. The [author instructions](../../doc/README.md#maintain-the-book)
require the full prompt history beside future generated artwork.

The staged site was served over local HTTP. The reading order traversed
all 81 pages in both directions. Each stop on the five topic routes linked
back to the topic index. Comparison with the 52-page baseline found no
lost page, article anchor, media source or download. The final scan checked
1,106 local link targets including fragments, with 227 distinct media and
download targets. Repository links were checked against paths in the local
checkout. External sites were not crawled.

Chromium opened all 81 pages at 1,440 × 940 in light mode and 390 × 844
in dark mode. Search reached Chapter 21 and its reference link returned to
the topic index. The browser opened the 15 referenced API pages without
local HTTP errors. The four recorded videos had readable H.264 streams.
These checks cover the documents and assets. They do not repeat every
showcase simulation or recreate the original Qtenv recordings.
