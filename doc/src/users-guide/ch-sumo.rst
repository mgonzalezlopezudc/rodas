.. _ug:cha:sumo:

.. _traffic-co-simulation-with-eclipse-sumo:

9. When SUMO changes the speed
==============================

.. figure:: figures/landscapes/sumo.webp
   :alt: A bus and cars wait while pedestrians cross a seafront street. Marks
         behind a yellow car illustrate successive positions in SUMO.
   :align: center
   :width: 100%

In ``DistributedLate``, the rear actuator asked the car to slow down
at 899.486 ms. At 900 ms the recorded speed was still 15 m/s.
At 1,000 ms it had fallen to 14.955 m/s. To understand why, imagine pausing OMNeT++
just before the 900 ms event. Who owns the car's speed?

**Eclipse SUMO** (Simulation of Urban MObility) advances individual
vehicles, pedestrians and traffic signals in time steps. It decides
how far each car travels, taking account of the road and other
vehicles. OMNeT++ schedules network events at their own timestamps.
A packet can arrive between two traffic steps.

Running the two models together and exchanging information during the
run is called **co-simulation**. RODAS reads positions from SUMO to
place the radios. A message received by one of those radios can in
turn lead to a speed request. To see the order of the exchange, let
us move the request to an earlier point on the clock.

.. _ug:sec:sumo:theory:

Follow a request across two traffic steps
-----------------------------------------

With a 100 ms traffic step, the network uses one set of positions and
speeds, called a **snapshot**, from 100 ms until the 200 ms update.
Follow the warning across the next two updates.

1. At 135 ms the application receives the warning. It queues a speed
   request using the 100 ms snapshot.
2. At 200 ms :ned:`SumoScenarioManager` advances traffic, publishes
   the new snapshot and submits requests made **before** 200 ms.
3. At 300 ms the new snapshot can show the effect. SUMO's car-following
   rules may also influence the speed.

.. admonition:: Exercise · Arriving exactly on the step

   Move the request to 200 ms. The traffic manager has scheduling
   priority −1 and the application event has priority 0. What is the
   first speed sample the request could change?

   **Run the manager first.** At 200 ms it completes the update
   before the application queues the request. The manager submits
   that request at 300 ms. The first possible effect is at 400 ms.
   By the same reasoning, a normal application event at exactly
   900 ms in our braking example misses the 900 ms submission.

Try the :doc:`signal advisory </showcases/mobility/sumo/doc/index>`
to separate submission from observation. These times depend on the
chosen step and event priorities.

.. container::
   :name: id1

   .. raw:: html

      <figure class="route-map" aria-label="When can a request change the observed speed?">
        <p>When can a request change the observed speed?</p>
        <div class="path-label">Request before the 200 ms update</div>
        <ol aria-label="Request before the 200 ms update">
          <li>135 ms<br>Queue</li>
          <li>200 ms<br>Submit</li>
          <li>300 ms<br>First possible effect</li>
        </ol>
        <div class="path-label">Request at 200 ms, after the manager runs</div>
        <ol aria-label="Request at 200 ms, after the manager runs">
          <li>200 ms<br>Queue</li>
          <li>300 ms<br>Submit</li>
          <li>400 ms<br>First possible effect</li>
        </ol>
        <p>An extra 65 ms before the request moves the first possible effect by a full 100 ms step.</p>
      </figure>

Why are the first speed changes different?
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Return to the 898 ms warning in :doc:`ch-automotive-platform`. Compare
``DistributedLate`` with ``DomainLate``. Both actuators use the same braking rate. Why does one car first slow to
14.955 m/s and the other to 14.550 m/s?

There are two clocks to follow. The actuator issues a target speed
immediately and updates it every **10 ms**. Each target is lower by
4.5 m/s² × 0.010 s = **0.045 m/s**. The traffic manager collects those
requests and submits them in order every **100 ms**. Count how many
requests are waiting at the first submission.

.. raw:: html

   <figure class="route-map" aria-label="Two first submissions at the same braking rate">
     <p>One target or ten?<small>Both cars start at 15 m/s. Times below are simulation times.</small></p>
     <div class="path-label">DistributedLate · one request before 900 ms</div>
     <ol aria-label="Distributed layout">
       <li class="device brake"><strong>899.486 ms</strong>First target of 14.955&nbsp;m/s</li>
       <li class="device manager"><strong>900 ms</strong>Submit one target</li>
       <li class="device vehicle"><strong>1,000 ms</strong>Observe 14.955&nbsp;m/s</li>
     </ol>
     <div class="path-label">DomainLate · ten requests before 1,000 ms</div>
     <ol aria-label="Domain layout">
       <li class="device brake"><strong>902.146 ms</strong>First target of 14.955&nbsp;m/s</li>
       <li class="device manager"><strong>1,000 ms</strong>Submit ten targets in order</li>
       <li class="device vehicle"><strong>1,100 ms</strong>Observe 14.550&nbsp;m/s</li>
     </ol>
     <p>The manager reads the current speed before submitting the waiting targets. The next traffic step reveals their effect.</p>
   </figure>

**Check the count.** In ``DomainLate`` the tenth request comes nine
intervals after the first, at 902.146 + 90 = 992.146 ms. Its target
is 15 − 10 × 0.045 = 14.550 m/s. In the log, find the ten
``SUMO set speed rear`` entries at 1 s. The last target matches the
next speed sample on this open road. A slower vehicle ahead could
limit the speed further.

Where is the antenna?
~~~~~~~~~~~~~~~~~~~~~

Now follow the opposite direction of the exchange. SUMO gives the
network a position for each car. If you place a radio directly at
that position, where will it be?

SUMO locates a vehicle at the center of the front bumper on the
ground plane. Its Cartesian coordinates already include the road
network's offset. A heading of 0° points north and 90° points east.
INET measures yaw counterclockwise from east. RODAS converts the angle
when updating the vehicle. For example, eastbound traffic has zero yaw.

.. math::

   \text{yaw}_{\text{INET}} = 90^\circ - \text{heading}_{\text{SUMO}}

For a roof antenna, offset its position from the bumper. Otherwise
a path that appears to pass above a car may cross its body in the
radio model. :ned:`SumoPhysicalEnvironment` updates the body and cabin
volumes at each step. An obstacle-loss model then determines how much
a particular path is attenuated.

.. important::

   Positions jump at step boundaries. With stock INET disable the radio
   medium's neighbor cache (``*.radioMedium.neighborCache.typename = ""``)
   so that an old list of nearby radios cannot hide a new neighbor.
   The extended framework checks for discontinuous motion automatically.

.. container::
   :name: id2

   .. raw:: html

      <figure class="route-map" aria-label="Placing an antenna 2 m behind the front bumper">
        <p>Placing an antenna 2 m behind the front bumper</p>
        <div class="path-label">Eastbound · SUMO heading 90°, INET yaw 0°</div>
        <ol aria-label="Eastbound · SUMO heading 90°, INET yaw 0°">
          <li>Bumper<br>(102, 30) m</li>
          <li>Subtract 2 m from x</li>
          <li>Antenna<br>(100, 30) m</li>
        </ol>
        <div class="path-label">Northbound · SUMO heading 0°, INET yaw 90°</div>
        <ol aria-label="Northbound · SUMO heading 0°, INET yaw 90°">
          <li>Bumper<br>(102, 30) m</li>
          <li>Subtract 2 m from y</li>
          <li>Antenna<br>(102, 28) m</li>
        </ol>
        <p>These are example coordinates in the horizontal plane. Rotate the offset with the vehicle, then add the mounting height to the ground elevation.</p>
      </figure>

.. _ug:sec:sumo:architecture:

How RODAS connects the two simulations
--------------------------------------

.. container::
   :name: id3

   .. raw:: html

      <figure class="route-map" aria-label="Who updates the position and who requests the speed?">
        <p>Who updates the position and who requests the speed?</p>
        <div class="path-label">From traffic to the network · an observation</div>
        <ol aria-label="From traffic to the network · an observation">
          <li class="device vehicle">SUMO advances the car</li>
          <li class="device manager">Manager publishes its position</li>
          <li>Mobility module moves the radio</li>
          <li class="device monitor">Qtenv shows the new position</li>
        </ol>
        <div class="path-label">From the network to traffic · a request</div>
        <ol aria-label="From the network to traffic · a request">
          <li class="device roadside">Station sends an advisory</li>
          <li class="device ecu">Car requests a lower speed</li>
          <li class="device manager">Manager submits the request</li>
          <li class="device vehicle">SUMO computes the next speed</li>
        </ol>
        <p>The radio uses the last published position even in a run without a display. Only a later traffic update can show the effect of a request.</p>
      </figure>

Choose how to run SUMO
~~~~~~~~~~~~~~~~~~~~~~

There are three useful starting points. For a question about the
shape of the junction you only need the map. To watch the traffic
change, you also need a running traffic simulator. You can run it
in a separate process or load it as a library.

To inspect a road map, open the ``.net.xml`` file through
:ned:`SumoRoadNetworkCanvasVisualizer` (2D) or
:ned:`SumoRoadNetworkOsgVisualizer` (3D). Both can draw the roads in
Qtenv without running SUMO.

For moving traffic, choose where SUMO runs. The RODAS build links both
libraries. Each OMNeT++ process can have one active SUMO session.

* With ``backend = "traci"``, :ned:`SumoScenarioManager` starts a
  separate ``sumo`` process without a graphical interface. The Traffic
  Control Interface (TraCI) carries commands and observations over a
  local IPv4 connection. On Linux you need the executable, matching
  headers, ``libtracicpp`` and kernel support for ``pidfd_open`` and
  ``pidfd_getfd``. The manager uses these calls to verify which process
  opened the port before connecting.
* With ``backend = "embedded"``, the manager calls ``libsumocpp``
  directly in the OMNeT++ process. There is no separate traffic
  process to launch.

Follow :doc:`/README` to load OMNeT++, INET and RODAS. Start this
live traffic example at the RODAS root. It uses embedded SUMO to avoid
a socket round trip for each observation.

.. code-block:: sh

   cd showcases/mobility/sumo/basic
   rodas --release -u Cmdenv -c General -r 0

To run SUMO in a separate process, append
``'--*.sumoManager.backend="traci"'`` to the simulation command.

.. _ug:sec:sumo:hosts:

Which road users need network hosts?
------------------------------------

If you know which car or pedestrian you want to follow, declare a
**fixed host** in NED. Use :ned:`SumoMobility` with :par:`vehicleId`
or :ned:`SumoPedestrianMobility` with :par:`personId`. Set
:par:`sumoManagerModule` and :par:`maxSpeed` on the mobility module.
The host stays at its initial position until the first sample.
After arrival, or during a gap in pedestrian observations, it stays
at the last position with zero velocity.

For traffic that comes and goes, let :ned:`SumoNodeManager` **create
and remove hosts**. Set :par:`hostType` to a vehicle model such as
``"ItsStation"`` or ``"AdhocHost"``, or set :par:`pedestrianHostType`
for people on foot. When a selected road user enters, the manager
creates a host in ``vehicle[]`` or ``pedestrian[]`` and positions its
radio at the entry point. The manager deletes the host at the end of
the trip.

To equip only some vehicles, select eligible IDs or types with
``vehicleIds`` or ``vehicleTypeIds``. The manager then applies the
probability ``equipmentRate`` to each eligible vehicle. With a fixed
``equipmentSeed`` the choice for each ID is repeatable. A rate of 0.5
does not guarantee exactly half the cars in a small run.

The following excerpt comes from ``SignalAdvisory`` in
``showcases/mobility/sumo/crossing``. The network supplies the host type.
The unequipped car still participates in traffic.

.. code-block:: ini

   *.sumoManager.sumoConfiguration = absFilePath("traffic.sumocfg")
   *.sumoManager.trafficLightIds = "crossing"
   *.sumoManager.observeVehicleLanes = true
   *.sumoManager.observeTrafficLightTiming = true
   *.nodeManager.equipmentRate = 0.5
   *.nodeManager.equipmentSeed = 42

.. _ug:sec:sumo:observations-control:

What can an application observe and change?
-------------------------------------------

Picture a car turning right while a pedestrian crosses. The signal
may allow travel straight ahead while the turn is restricted. A
**movement** specifies a path through the junction from an incoming
lane to an outgoing one. The application needs to associate the car
with the correct movement before interpreting a light.

Choose what :ned:`SumoScenarioManager` should report at each step.

- Enable :par:`observePedestrians` to track walking and waiting
  pedestrians and learn when each starts and finishes a trip.
- Enable :par:`observeVehicleLanes` to find the current road segment,
  lane, distance along that lane and next traffic light.
- List the signal controllers in :par:`trafficLightIds` to read the
  light for each permitted movement. Enable :par:`observeTrafficLightTiming`
  for the active program, phase number and predicted next change.
- List SUMO lane area detectors (E2) in :par:`laneAreaDetectorIds`
  to count vehicles and those at a halt over the last step. Define
  their locations in a SUMO additional file.

A network application can request a new speed, route or traffic light
phase. For example, :ned:`SumoSignalAdvisorySender` sends a roadside
observation to :ned:`SumoSignalAdvisoryReceiver`. For a fresh advisory about
the next signal, the receiver checks that the car has priority green
and can reach the signal at the proposed speed before the phase changes.
It can then request that speed for a limited time. The next steps in
SUMO determine how the car moves.

If two applications request speed limits of 12 and 8 m/s on the same
vehicle, the speed arbiter selects 8 m/s. When that request expires,
the 12 m/s limit still applies. With no remaining requests, SUMO resumes
normal car-following. Before changing a route or signal, the manager
checks that the vehicle's current road or the signal program and phase
still match the request.

.. _ug:sec:sumo:visualization:

Read the same crossing in 2D and 3D
-----------------------------------

Qtenv draws both views from the same SUMO snapshot. In the 2D view,
inspect three layers.

* :ned:`SumoRoadNetworkCanvasVisualizer` draws road centerlines.
  Enable :par:`displayRoadSurfaces` to see lane widths, sidewalks
  and pedestrian crossings.
* :ned:`SumoTrafficCanvasVisualizer` draws markers for road users
  such as cars without radios.
* :ned:`SumoTrafficLightCanvasVisualizer` draws an arrow for each
  permitted movement. Enable :par:`displaySignalHeads` for three
  lamps or a pedestrian WALK or WAIT indication.

For a 3D view, build OMNeT++ and INET with OpenSceneGraph (OSG).
The corresponding modules are :ned:`SumoRoadNetworkOsgVisualizer`,
:ned:`SumoTrafficOsgVisualizer` and :ned:`SumoTrafficLightOsgVisualizer`.

.. figure:: figures/sumo_qtenv_crossing_2d.png
   :align: center
   :width: 84%
   :alt: Overhead view of an intersection with vehicles, a pedestrian, a roadside unit and crossing signals.

   Find the pedestrian and the roadside unit in the overhead view.
   The WALK and WAIT indications apply to the crossing. Cars without
   network hosts can appear as traffic markers.

.. figure:: figures/sumo_qtenv_crossing_3d.png
   :align: center
   :width: 84%
   :alt: Street view of the same intersection showing signal poles and a pedestrian on the sidewalk.

   In the 3D view of the same crossing, locate the pedestrian on the
   sidewalk and the signal poles alongside the road.

.. _ug:sec:sumo:licensing:

Licensing Note
--------------

Eclipse SUMO is installed separately and linked dynamically. SUMO's source code
is available under EPL-2.0 or, under its secondary-license terms,
GPL-2.0-or-later. The packaged Linux TraCI client links the standard C and C++
runtimes. See the `SUMO dependency licenses
<https://eclipse.dev/sumo/docs/Libraries_Licenses.html>`__ for the executable's
additional dependencies and distribution terms.

.. _ug:sec:sumo:next:

Compare traffic and network observations
----------------------------------------

Compare the :doc:`Wi-Fi telemetry </showcases/mobility/sumo/doc/index>`
and :doc:`motorway warning </showcases/wireless/itsg5/highway/doc/index>`.
Mark the reception, request, submission and first affected traffic
sample in each trace. See :doc:`/developers-guide/ch-sumo` for the
event order.

To see what changes when the traffic clock ticks faster, compare
:doc:`six step sizes </research-guide/ch-phase>`. Which statistic would
hide the difference between frequent small delays and rare large ones?

So far we have assumed the warning reaches the car. When cars enter
and leave radio range, how can the sender even know whom to warn?
In :doc:`ch-its-g5` we will send a message to a stretch of road.
