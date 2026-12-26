.. _ug:cha:sumo:

Traffic Co-Simulation with Eclipse SUMO
=======================================

.. figure:: figures/landscapes/sumo.webp
   :alt: A bus and cars wait while pedestrians cross a seafront street. Marks
         behind a yellow car illustrate successive positions in SUMO.
   :align: center
   :width: 100%

A warning reaches a car at 135 ms. The car asks to slow down. At 200 ms
you check the speed and find it unchanged. The request can be on time
and still have no visible effect until 300 ms.

Two clocks matter here. OMNeT++ schedules each network event at its own
timestamp. Eclipse SUMO (Simulation of Urban MObility) advances
vehicles, pedestrians and traffic lights in steps. In **co-simulation**
the two exchange information as they run. RODAS gives the radios their
positions from SUMO and sends the applications' requests back to SUMO.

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

At a shared timestamp the manager runs at priority −1, before ordinary
network events at priority 0. A request at exactly 200 ms misses that
submission. It is eligible at 300 ms and can first affect the 400 ms
sample. See the :doc:`signal advisory </showcases/mobility/sumo/doc/index>`
for a runnable comparison.

.. figure:: figures/sumo_step_quantization.png
   :align: center
   :width: 100%
   :alt: A request that misses the current update waits until the next SUMO step.

   A small change in network delay can move a command across a traffic
   step. Compare warnings at 810 and 898 ms in
   :doc:`ch-automotive-platform`.

Where is the antenna?
~~~~~~~~~~~~~~~~~~~~~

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

.. figure:: figures/sumo_coords_and_carfollowing.svg
   :align: center
   :width: 100%
   :alt: The position and heading define a vehicle’s pose. A following vehicle adjusts its speed to the vehicle ahead.

   A shows how to convert a vehicle's position and heading. B shows
   how antenna height changes which paths cross a truck. In C, follow
   the request made between steps to the first later speed sample.

.. _ug:sec:sumo:architecture:

How RODAS connects the two simulations
--------------------------------------

.. figure:: figures/sumo_architecture.svg
   :align: center
   :width: 100%
   :alt: SUMO supplies road user positions through the manager. Network applications return commands through the same manager.

   Follow a vehicle position from SUMO to the mobility model, radio
   and display. Follow a speed request back through the manager to
   SUMO. The two directions have different timing.

Choose how to run SUMO
~~~~~~~~~~~~~~~~~~~~~~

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
live traffic example at the RODAS root.

.. code-block:: sh

   cd showcases/mobility/sumo/basic
   rodas --release -u Cmdenv -c General -r 0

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

Choose the observations your application needs on
:ned:`SumoScenarioManager`.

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

Try :doc:`/showcases/mobility/sumo/doc/index` for Wi-Fi telemetry and
:doc:`/showcases/wireless/itsg5/highway/doc/index` for a geographic
warning. In both, compare the receive time with the first affected
traffic sample. See :doc:`/developers-guide/ch-sumo` for the event order.
