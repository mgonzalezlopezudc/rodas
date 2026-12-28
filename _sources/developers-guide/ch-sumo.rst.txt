.. _dg:cha:sumo:

.. _eclipse-sumo-integration-architecture:

32. Coupling traffic and network events
=======================================

.. figure:: figures/landscapes/dev-sumo.webp
   :alt: An engineer compares the positions of a bus and a car on a seafront
         roundabout with their positions in a simulation on a tablet.
   :align: center
   :width: 100%

A controller requests a lower speed while handling the notification that
SUMO has finished a step. The manager still has to submit the queued
requests. Will it pick up this one?

The manager submits only requests made **before** the step boundary. A
request from the listener waits until the next step. To explain a delay,
record when the application made the request, when RODAS submitted it
and when SUMO first reported a different speed.

.. figure:: figures/openings/dev-step.svg
   :alt: At each step the manager publishes the new traffic snapshot, then submits requests made before that step boundary.
   :align: center
   :width: 100%

See :doc:`/users-guide/ch-sumo` for configuration and
:doc:`/users-guide/ch-cooperative-driving` for a braking example.

.. _dg:sec:sumo:design-rationale:

Choose the traffic backend
--------------------------

:cpp:`SumoTraCISession` launches a separate ``sumo`` process and sends
commands over the Traffic Control Interface (TraCI). On Linux it uses
``pidfd_open`` and ``pidfd_getfd`` to check that the loopback socket
belongs to the child before connecting. Check these permissions first
if a restricted environment prevents startup.

:cpp:`SumoEmbeddedSession` runs SUMO in the simulator process via
``libsumo``. The two backends implement :cpp:`SumoSession` and share
observation readers in ``SumoObservationReader.h``. The standalone
build links both libraries. When comparing backends, keep SUMO input,
version, seed and step size fixed and compare the observations used
by the application.

.. _dg:sec:sumo:classes:

Who owns the traffic state?
---------------------------

.. container::
   :name: id1

   .. raw:: html

      <figure class="route-map" aria-label="Where did this position come from?">
        <p>Where did this position come from?</p>
        <div class="path-label">At a traffic update</div>
        <ol aria-label="At a traffic update">
          <li class="device server">Session reads SUMO state</li>
          <li class="device manager">Manager publishes a snapshot</li>
          <li>Mobility module looks up its ID</li>
        </ol>
        <div class="path-label">When a vehicle leaves</div>
        <ol aria-label="When a vehicle leaves">
          <li>ID disappears from traffic</li>
          <li>Node manager removes the dynamic host</li>
          <li>Mobility module releases its binding</li>
        </ol>
        <p>A missing radio packet alone cannot tell you that the car left. Check the traffic snapshot for its ID first. The removal path applies to dynamically managed hosts.</p>
      </figure>

* :cpp:`SumoSession` permits one active session per simulator process.
  It provides ``advance()``, observation readers and commands for
  speed, route and traffic signal phase.
* :cpp:`SumoScenarioManager` owns the session and the latest
  ``Snapshot``. A snapshot holds the observations for one step.
  Copy values you need for later comparison before the next update.
* :cpp:`SumoMobility` and :cpp:`SumoPedestrianMobility` bind by vehicle
  or person ID. The manager keeps references to these modules. The
  modules remove their bindings on destruction.
* :cpp:`SumoNodeManager` can create and remove hosts as traffic enters
  and leaves. Trace this separately from a radio losing contact with a
  host that is still present.

Start in ``src/rodas/mobility/sumo/`` for session and step handling.
See ``node/sumo/`` for hosts, ``environment/sumo/`` for obstacles and
``applications/sumo/`` for consumers of the observations.

.. _dg:sec:sumo:step-sequence:

Follow a step and the requests it can submit
--------------------------------------------

The manager schedules ``stepTimer`` at priority −1. A regular priority
zero event at the same time therefore sees the new traffic state.

.. container:: message-path
   :name: id2

   What the manager does at a step boundary

   #. **Advance** Ask SUMO for the next road state.
   #. **Commit** Validate the observations and publish the snapshot.
   #. **Notify** Emit stepCompleted so listeners can respond.
   #. **Submit** Send eligible requests to SUMO.

   A listener can read the new snapshot immediately. A request it makes
   during this notification is too new for the submission at the end of the
   same step.

``commitSnapshot()`` checks the speed and position bounds of the bound
mobility modules before replacing the current snapshot. If one vehicle
exceeds its limits, other hosts do not advance to a partly validated
traffic state.

After ``stepCompleted``, ``submitTrafficRequests()`` processes commands
with ``requestedAt < snapshot.time``. Consider a 100 ms traffic step.

.. list-table::
   :header-rows: 1

   * - Application requests a speed
     - Manager can submit it
     - First later sample to inspect
   * - 135 ms, between steps
     - 200 ms
     - 300 ms
   * - 200 ms, in a ``stepCompleted`` listener
     - 300 ms
     - 400 ms

The strict inequality also covers requests made inside the listener.
The last column gives the earliest observation opportunity. The
vehicle may need several steps to reach the target.

.. _dg:sec:sumo:discontinuous:

Account for position jumps at the radio
---------------------------------------

Between SUMO updates the last position is held. A vehicle can cross a
spatial cache boundary in one update. Both SUMO mobility classes report
``isPositionContinuous() == false``.

In the extended framework :cpp:`RadioMedium` tracks these radios in
``discontinuouslyMovingRadios``. While the set is nonempty,
:fun:`sendToAffectedRadios()` bypasses the neighbor cache and evaluates
candidate radios directly. Stock INET 4.8.0 does not use this flag.
Disable the neighbor cache for abrupt position changes as described in
:doc:`/COMPATIBILITY`.

.. _dg:sec:sumo:extending:

Write a controller
------------------

Resolve the mobility module or manager, for example with
``ModuleRefByPar``. Read ``manager->getSnapshot()`` for the traffic
state, or ``mobility->getApproach()`` for the vehicle's approach to
an intersection. Subscribe to ``SumoScenarioManager::stepCompletedSignal``
if the controller should run once per traffic step.

.. code-block:: c++

   void MyAdvisoryApp::handleWarning(double targetSpeedMps)
   {
       if (mobility->hasLiveSample())
           mobility->requestSpeed(targetSpeedMps);
   }

   void MySignalController::requestPhase(const std::string& tlsId,
       const std::string& programId, int currentPhase, int nextPhase)
   {
       sumoManager->requestTrafficLightPhase(tlsId, programId, currentPhase, nextPhase);
   }

A phase request names the signal program and phase observed by the
controller. The manager discards it if either has changed by submission
time. It also discards additional requests for the same signal within
that step. Check the manager log before attributing an unchanged light
to a lost packet.

Add a new observation or command
--------------------------------

1. Extend the plain-data structs in ``SumoSession.h`` and
   ``SumoScenarioManager::Snapshot`` in ``SumoScenarioManager.h``.
2. Add the virtual reader or command method to :cpp:`SumoSession`.
3. Implement the same units and semantics in :cpp:`SumoTraCISession` (via ``libtraci::*``),
   :cpp:`SumoEmbeddedSession` (via ``libsumo::*``), and share common code in
   the templates in ``SumoObservationReader.h``.
4. Populate the new field in
   :fun:`SumoScenarioManager::readOptionalObservations()` or dispatch the new
   command in :fun:`SumoScenarioManager::submitTrafficRequests()`.


Exercise the strict step boundary
----------------------------------

The :doc:`SUMO lab </users-guide/ch-sumo>` uses a traffic step to update
network mobility. See the `manager declaration
<../ned/rodas.mobility.sumo.SumoScenarioManager.html>`__, its `step handler
<../cpp/SumoScenarioManager_8cc.html>`__, the `architecture record
<https://github.com/mgonzalezlopezudc/rodas/blob/11c27e61/doc/project/design/sumo-model-architecture.md>`__ and `module anatomy
<https://github.com/mgonzalezlopezudc/rodas/blob/11c27e61/doc/project/design/sumo-anatomy.md>`__.

.. list-table:: A speed request made during a notification
   :header-rows: 1
   :class: observation-table

   * - Time
     - What happens in this order
   * - 200 ms
     - The manager advances traffic, validates the snapshot and publishes it.
   * - 200 ms
     - A listener requests a speed change during ``stepCompleted``.
   * - 200 ms
     - The manager submits older requests. This one has
       ``requestedAt = 200 ms`` and stays pending.
   * - 300 ms
     - The manager publishes the next snapshot, then submits the request.
   * - 400 ms
     - This is the first snapshot that can reflect the change.

The times assume 100 ms steps. An eligible submission does not guarantee that
the vehicle reaches its target in the next sample. Traffic constraints and
the requested speed change determine the subsequent movement.

**Exercise.** Change the SUMO configuration's ``step-length`` from 0.1 s to
0.2 s, and issue a request in the 200 ms notification. What is the earliest
snapshot that can reflect it? Keep the route, seed and command fixed.

**Answer.** The request is retained at 200 ms, submitted after the 400 ms
snapshot, and can first affect the 600 ms snapshot. The strict comparison
``requestedAt < snapshot.time`` remains the same. A change in the 200 ms or
400 ms snapshot attributed to this request would require investigation. Compare
the submitted-command trace and other traffic influences before deciding the
manager applied it early.

We have traced one request to its first possible effect. In
:doc:`ch-its-g5`, work back from several radio transmissions to find
how many warnings the vehicle actually issued.
