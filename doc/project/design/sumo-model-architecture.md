# How RODAS synchronizes SUMO and network events

At 200 ms, a car sends a packet just as SUMO updates its position. Which
position does the radio use? `SumoScenarioManager` runs the update before an
ordinary priority-zero send, so the radio sees the new position. Between
updates it uses the most recent sample of position and orientation (the
**pose**).

A speed request made at that same instant has to wait. The manager submits
only requests that arrived strictly before the traffic update.

See [which modules participate](sumo-anatomy.md), [how to configure the
models](../../src/users-guide/ch-sumo.rst) and [where to trace the step
in C++](../../src/developers-guide/ch-sumo.rst).

## The pose a packet sees

In the basic showcase, the 100 ms snapshot puts `lead` at `(20, 10, 0)` m and `follow` at `(10, 10, 0)` m. Its first broadcast at 150 ms uses these positions, 10 m apart. The transmission and reception both finish before the 200 ms update. [Basic configuration](../../../showcases/mobility/sumo/basic/omnetpp.ini) · [Pose and packet trace check](../../../tests/misc/sumo/check-showcase.py)

The boundary check schedules that first send at 200 ms. The timer event publishes the 200 ms snapshot before the send event runs, even though both events have the same timestamp. The transmission starts from `lead`'s updated position of `(21.5, 10, 0)` m. [Sampled-position radio check](../../../tests/misc/sumo/check-followup-showcases.py)

```mermaid
flowchart LR
    First["100 ms<br/>Snapshot puts lead at x = 20 m"]
    First -->|"Basic showcase"| Mid["150 ms<br/>Send from x = 20 m"]
    First -->|"Boundary check"| Update["200 ms<br/>Snapshot puts lead at x = 21.5 m"]
    Update -->|"Later event at the same time"| Send["200 ms<br/>Send from x = 21.5 m"]
```

SUMO reports the center of the vehicle's front bumper. The integration uses that point in the XY plane at `z = 0`. In the basic road file the lane is already at `y = 10 m` after applying the network offset, so a car on the lane also appears at `y = 10 m` in INET. SUMO measures heading clockwise from north. INET uses yaw measured from positive X, so `SumoMobility` computes `90° - heading`. In the mobility test, a heading of `90°` and a speed of `5 m/s` give yaw `0°` and velocity `(5, 0, 0) m/s`. [Basic road XML](../../../showcases/mobility/sumo/basic/road.net.xml) · [User guide](../../src/users-guide/ch-sumo.rst) · [Pose conversion](../../../src/rodas/mobility/sumo/SumoMobility.cc) · [Mobility check](../../../tests/misc/sumo/SumoMobility.test)

### A receiver can enter range in one step

A neighbor cache saves work by keeping a list of nearby radios. A vehicle
can cross the range boundary between cache refreshes because
[`SumoMobility`](../../../src/rodas/mobility/sumo/SumoMobility.h)
changes position in steps. A stale list can omit a receiver.

The [extended INET build](../../../COMPATIBILITY.md) bypasses that cache
for recipient selection when any radio reports discontinuous motion.
The medium still applies its reception filters. Stock INET 4.8.0 does
not consult the continuity flag. On stock INET disable the neighbor
cache as in [connected braking](../../../examples/automotive/connected/omnetpp.ini)
with `*.radioMedium.neighborCache.typename = ""`. See the
[sampled-position example](../../../tests/misc/sumo/check-followup-showcases.py).

## State and its owners

| State | Owner and lifetime |
| --- | --- |
| Routes, vehicle motion and signal programs | SUMO calculates how traffic evolves for the lifetime of the session. [Shared sampler](../../../src/rodas/mobility/sumo/SumoObservationReader.h) |
| Connection or in-process simulation | The scenario manager owns the `SumoSession` adapter. Both backends share a guard that allows one active session per OMNeT++ process. [Session guard](../../../src/rodas/mobility/sumo/SumoSession.cc) |
| Latest traffic snapshot, vehicle-to-mobility bindings and queued traffic requests | The manager replaces the snapshot each step and allows one mobility binding per SUMO vehicle ID. `getSnapshot()` returns a const reference to the current snapshot. A reader can copy it to keep a historical record. [Manager state](../../../src/rodas/mobility/sumo/SumoScenarioManager.h) |
| Pose, velocity and acceleration for one INET host | Its `SumoMobility` stores the values returned to the antenna and other `IMobility` callers. [Mobility queries](../../../src/rodas/mobility/sumo/SumoMobility.h) |
| Dynamically created host modules | `SumoNodeManager` tracks each created host by OMNeT++ module ID, keyed by SUMO vehicle ID. The host also has an index in `vehicle[]`, which comes from the order of creation. [Node manager](../../../src/rodas/node/sumo/SumoNodeManager.cc) |
| Pedestrian poses, trip events, and bindings | With observation enabled, the scenario manager publishes pedestrian samples and person departure and arrival lists in the same snapshot as vehicle and signal data. Separate binding maps allow a person and a vehicle to share an ID string. A bound `SumoPedestrianMobility` holds the pose and velocity returned to the antenna. [Manager state](../../../src/rodas/mobility/sumo/SumoScenarioManager.h) · [Pedestrian mobility](../../../src/rodas/mobility/sumo/SumoPedestrianMobility.cc) |

`SumoSession::advance()` returns the backend's `SumoObservation`. Its time is a floating-point value in seconds. The manager validates that value against the scheduled event and stores the event's `simtime_t` in the published `Snapshot`. Both structs hold vehicle samples by ID. The observation includes any vehicles starting to teleport and the snapshot adds the configured signal and detector observations. [Session data types](../../../src/rodas/mobility/sumo/SumoSession.h) · [Manager data types](../../../src/rodas/mobility/sumo/SumoScenarioManager.h) · [Snapshot validation](../../../src/rodas/mobility/sumo/SumoScenarioManager.cc)

```mermaid
classDiagram
    direction TB
    class SumoSession {
        <<abstract>>
        +advance() SumoObservation
    }
    class SumoScenarioManager {
        +getSnapshot()
    }
    class SumoObservation {
        +double time
        +departed
        +arrived
        +teleporting
    }
    class Snapshot["SumoScenarioManager::Snapshot"] {
        +simtime_t time
        +departed
        +arrived
        +trafficLights
        +trafficLightTiming
        +laneAreaCounts
    }
    class TrafficRequest["SumoScenarioManager::TrafficRequest"] {
        +requestedAt
        +command
    }
    class SumoVehicleState {
        +position
        +heading
        +speed
        +acceleration
    }
    SumoSession ..> SumoObservation : returns
    SumoScenarioManager ..> SumoObservation : validates
    SumoScenarioManager *-- "1" Snapshot : stores latest
    SumoScenarioManager *-- "0..*" TrafficRequest : queues
    SumoObservation *-- "0..*" SumoVehicleState : vehicles
    Snapshot *-- "0..*" SumoVehicleState : vehicles
```

## One traffic step

The manager requires SUMO to start at zero and use a positive, whole-millisecond step length that OMNeT++ can represent. With a 100 ms step it schedules traffic events at 100 ms, 200 ms, and so on. The timer's priority of `-1` gives it precedence over priority `0` at the same timestamp. Each `Simulation::step(0)` call advances one native SUMO step, so the manager sees departures and arrivals even for vehicles that appear only briefly. [Clock and timer](../../../src/rodas/mobility/sumo/SumoScenarioManager.cc) · [Shared sampler](../../../src/rodas/mobility/sumo/SumoObservationReader.h)

```mermaid
sequenceDiagram
    participant M as SumoScenarioManager
    participant S as SUMO session
    participant P as Existing mobility modules
    participant N as SumoNodeManager
    M->>S: Advance one native step and read vehicles
    S-->>M: Timed samples and vehicle events
    M->>M: Validate the observation
    M->>S: Read configured traffic lights and detectors
    S-->>M: Signal and detector observations
    M->>M: Check bounds and store snapshot
    M->>P: Update all existing bindings
    Note over P: Changed modules emit mobilityStateChanged
    Note over M: Emit stepCompleted with the snapshot time
    opt Dynamic hosts enabled
        M->>N: Invoke stepCompleted listener
        N->>M: Read the published snapshot
        N-->>M: Return after removing and creating hosts
    end
    M->>S: Submit eligible traffic requests
    Note over M: Return to the OMNeT++ event loop
```

The manager rejects inconsistent times, invalid samples and vehicles that disappear without an arrival event. It also rejects a SUMO teleport, where the traffic simulator removes a vehicle from its route to move it past a blockage. For existing bindings, the sample must also satisfy the mobility module's position limits and `maxSpeed`. All of those checks run before the manager stores the snapshot or updates the poses. For example, the mobility test gives car `b` an out-of-bounds position at 300 ms. The manager rejects the whole snapshot, so car `a` keeps its position from 200 ms. [Validation code](../../../src/rodas/mobility/sumo/SumoScenarioManager.cc) · [Synchronization check](../../../tests/misc/sumo/SumoSynchronization.test) · [Mobility check](../../../tests/misc/sumo/SumoMobility.test)

All existing bindings receive the new pose and motion values before the first `mobilityStateChanged` notification. The manager then emits `stepCompleted` even in scenarios with only predefined hosts. `SumoNodeManager` creates and removes hosts inside its callback. Another listener can read the current snapshot during the signal, but which dynamic hosts exist at that point depends on listener order. By the time the timer event returns, the host set for that step is ready. [Snapshot commit and signal](../../../src/rodas/mobility/sumo/SumoScenarioManager.cc) · [Node manager callback](../../../src/rodas/node/sumo/SumoNodeManager.cc)

For a comparison with standalone SUMO output, match vehicles and steps as well as timestamps. The basic showcase checker aligns the first SUMO floating car data timestamp at `0.00 s` with the first RODAS snapshot at `0.10 s`, when `lead` is at `(20, 10, 0)` m. The checker uses that one-step offset for this fixture. [Standalone trace procedure](../../../tests/misc/sumo/README.md) · [Trace alignment](../../../tests/misc/sumo/check-showcase.py)

## Host and session lifetimes

**Predefined vehicles.** A host declared in the network keeps its configured initial pose until its first sample. When the car arrives, its host remains with the last pose and zero linear velocity and acceleration.

**Dynamic vehicles.** A host created during a run takes its initial position from the snapshot that triggered its creation. The node manager removes hosts when their vehicles finish their trips. It checks each new vehicle’s ID and initial type. For eligible vehicles it uses the equipment rate and random seed to choose which get hosts. The order in which vehicles arrive does not change this selection. When type filtering is enabled, the scenario manager reads each type at the first active sample and retains it in the snapshot through the trip. The vehicle remains in the traffic snapshot regardless of selection. [Mobility](../../../src/rodas/mobility/sumo/SumoMobility.cc) · [Node manager](../../../src/rodas/node/sumo/SumoNodeManager.cc) · [Equipment check](../../../tests/misc/sumo/SumoVehicleEquipment.test) · [Dynamic host check](../../../tests/misc/sumo/SumoDynamicHost.test)

**Pedestrians.** The reader accepts walks and on-foot stops. A person waiting at a signal is still in a walk. A person waiting to board is already in a ride stage. Trip events describe the whole trip, so a person can depart without a usable pose or lose a pose without arriving. The manager validates samples and bounds before publishing the snapshot and updates existing vehicle and pedestrian poses before the first mobility notification. [Pedestrian reader](../../../src/rodas/mobility/sumo/SumoObservationReader.h) · [Snapshot commit](../../../src/rodas/mobility/sumo/SumoScenarioManager.cc)

A dynamic host in `pedestrian[]` exists while the manager has a usable on-foot sample. It keeps a host through a stationary sample, removes it on a gap, and creates a fresh host if a usable sample returns. A predefined binding takes precedence over dynamic creation and holds its last pose with zero velocity during a gap. The canvas draws an independent marker for each currently sampled unbound person. Its pedestrian layer sits above the default signal overlay so the marker stays visible while waiting and crossing. [Host lifecycle](../../../src/rodas/node/sumo/SumoNodeManager.cc) · [Traffic canvas](../../../src/rodas/visualizer/canvas/sumo/traffic/SumoTrafficCanvasVisualizer.cc)

Removing a host unbinds its mobility, calls its finish hooks and deletes its module tree. The radio destructor unregisters the radio from the medium. The dynamic-host test starts reception just before 200 ms and removes one host at the 200 ms step. With the sender removed, the surviving receiver can finish reception with the channel information retained by the transmission. With the receiver removed, that host delivers no packet. Radio cleanup and transmission records are implemented in the INET dependency. See the [framework notes](../../../COMPATIBILITY.md) and [Dynamic host check](../../../tests/misc/sumo/SumoDynamicHost.test)

**Session shutdown.** The manager closes the session at the end of the run and releases the adapter if startup or a traffic step fails. A step failure after publication, such as a failure while initializing a dynamic host, ends the run with the snapshot already published. On shutdown the TraCI adapter closes its client and reaps its child. On startup it checks that the child owns the listening socket before connecting over IPv4 loopback, with time limits for waiting on the listener and completing the handshake. The embedded adapter opens and closes the simulation inside the simulation process. [Scenario manager](../../../src/rodas/mobility/sumo/SumoScenarioManager.cc) · [TraCI lifecycle](../../../src/rodas/mobility/sumo/SumoTraCISession.cc) · [Embedded lifecycle](../../../src/rodas/mobility/sumo/embedded/SumoEmbeddedSession.cc)

## Speed feedback

In the hazard-warning showcase, `follow` broadcasts a UDP warning at 135 ms. When `lead` receives it shortly afterward, its application requests 14.7 m/s. At 200 ms the manager publishes the step's road state, then sends the queued request to SUMO. The 300 ms sample is the first to show `lead` at 14.7 m/s. With `NoResponse`, `lead` receives the same warning and remains at 15 m/s at 300 ms. [Warning configuration](../../../showcases/mobility/sumo/hazardwarning/omnetpp.ini) · [Warning trace check](../../../tests/misc/sumo/check-followup-showcases.py)

For example, the [connected braking experiment](../../../examples/automotive/connected/)
queues a direct request at 810.248 ms or a request through the car's
networks at 812.146 ms. Both reach the 900 ms submission. The first
slower sample appears at 1,000 ms.

The manager queues requests in call order. Only the mobility module bound to an active vehicle can request a speed. The target must be finite and nonnegative. At the end of a traffic step, the manager sends requests made strictly before that step's timestamp. It drops a queued request if the vehicle has arrived or is absent at submission time. The speed reported to INET comes from a later SUMO sample. `releaseSpeedControl()` follows the same queue and maps to SUMO's `setSpeed(id, -1)`, which restores ordinary speed control. [Mobility API](../../../src/rodas/mobility/sumo/SumoMobility.cc) · [Request queue](../../../src/rodas/mobility/sumo/SumoScenarioManager.cc) · [TraCI speed command](../../../src/rodas/mobility/sumo/SumoTraCISession.cc) · [Embedded speed command](../../../src/rodas/mobility/sumo/embedded/SumoEmbeddedSession.cc)

The speed-control test calls the request API directly in two separate runs. A request at 200 ms waits until after the 300 ms snapshot. The strict timestamp rule gives a request made inside a `stepCompleted` listener the same submission time as a request made in an ordinary event with that timestamp. [Request queue](../../../src/rodas/mobility/sumo/SumoScenarioManager.cc) · [Speed control check](../../../tests/misc/sumo/SumoSpeedControl.test)

```mermaid
flowchart LR
    R1["Request at 135 ms"] --> S1["Submit after the 200 ms snapshot"] --> O1["First slower sample at 300 ms"]
    R2["Request at 200 ms"] --> S2["Submit after the 300 ms snapshot"] --> O2["First slower sample at 400 ms"]
```

## Route and phase requests

`SumoMobility::requestRoute()` queues a new sequence of road segments (SUMO edges) for the bound vehicle. It requires the observed current edge to match the first edge of the route. Submission checks the latest snapshot again and drops requests for vehicles that have since arrived or left that edge. The test queues a detour on an approach to an unsignalized fork, and the next observed branch distinguishes the detour from the original route. [Route check](../../../tests/misc/sumo/SumoRouteControl.test)

`SumoScenarioManager::requestTrafficLightPhase()` queues a target phase for a named controller and the program and phase expected at submission. The first matching request for that controller in a step is submitted. The calling controller chooses which phase to enter. To let conflicting traffic clear the junction, it can request yellow and let the existing SUMO program handle the rest of the transition. In the detector fixture, a queued vehicle triggers a request for yellow, and SUMO runs yellow and all-red before providing the opposing green. A configured signal's optional timing reports an absolute estimate of its next switch. The old phase can still appear in the snapshot at that timestamp. In the [emergency corridor](../../../showcases/wireless/itsg5/sumo/README.md#emergency-priority-at-two-signals), the manager submitted the requests at 1.1 s and both signals first showed yellow at 1.2 s. [Timing check](../../../tests/misc/sumo/SumoTrafficLightTiming.test) · [Phase control check](../../../tests/misc/sumo/SumoTrafficLightControl.test)
