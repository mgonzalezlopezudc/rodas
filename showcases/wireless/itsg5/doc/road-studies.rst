Junctions, moving obstacles and connected braking
=================================================

A car spends 2.7 fewer seconds waiting at a red light and still takes
31.6 s to finish the trip. It spent the time approaching the junction
more slowly. To tell who benefits from a message, follow the whole trip
and check what happened to the cars on the other road.

Use the extended build from :doc:`/README`. Start each command block at
the repository root. Unless stated otherwise, these examples use OMNeT++
seed set 0 and SUMO seed 42.

Which moving car accepts the warning?
--------------------------------------

.. code-block:: sh

   cd showcases/wireless/itsg5/sumo
   for c in Profile1 Profile2 Mixed; do
       rodas --release -u Cmdenv -c "$c" -r 0
   done

``SumoNodeManager`` creates a station for each equipped car. ``SumoMobility``
updates its position every 100 ms. The roadside station issues a warning
for a circle of radius 35 m. Look at ``denmReceived:count``. In ``Profile1``,
``vehicle[0]`` accepts one warning, while ``vehicle[1]`` accepts none even
though it receives six position reports. Radio reach and geographic
eligibility answer different questions. Watch ``vehicle[2]`` leave the
simulation as its trip ends.

Which signal applies to my lane?
--------------------------------

.. code-block:: sh

   cd showcases/wireless/itsg5/sumo
   rodas --release -u Cmdenv -f intersection.ini -c Intersection -r 0

``SumoIntersectionStateProvider`` reads the signal program and junction map.
``MapemService`` sends the lane map (MAPEM) once per second. ``SpatemService``
sends the signal phase and timing (SPATEM) after each traffic step.
``IntersectionObservationApp`` matches the vehicle's lane pair to the
signal group in the map. A west-to-east vehicle needs group 2. A
south-to-east vehicle needs group 1.

Read ``movementPhase`` at about 0.3002 s in ``Intersection``. The two
observers report different phases because their cars will cross the same
junction from different directions.

.. list-table::
   :header-rows: 1

   * - Car
     - Entrance → exit
     - Signal group
     - Phase at the receiver
   * - ``vehicle[0]`` from the south
     - 2 → 3
     - 1
     - 6, protected green
   * - ``vehicle[1]`` from the west
     - 1 → 3
     - 2
     - 3, red

At about 1.3002 s the south approach changes to phase 8, the yellow
clearance interval. Compare ``movementObservationAge`` with
``movementTimingBound``. The first gives the age of the information.
The second gives the earliest possible phase change in simulation
seconds. The observer reports −1 when it lacks a usable phase, for
example before the first map arrives or once the report is 300 ms old.

Who benefits from changing speed or signal timing?
--------------------------------------------------

.. code-block:: sh

   cd showcases/wireless/itsg5/sumo
   for c in IntersectionNoAdvice IntersectionPerfectAdvice IntersectionSpeedAdvice \
            CorridorFixed CorridorUnmatched CorridorPriority; do
       rodas --release -u Cmdenv -f intersection.ini -c "$c" -r 0
   done

In the first three runs, compare ordinary driving with advice based on
direct SUMO timing and advice based on radio messages. On red the
observer divides the distance to the stop line by the time until the
earliest possible phase change. For example, 30 m and 8 s give a speed
cap of 3.75 m/s. A change can leave the light red for this car while
cross traffic clears the junction.

In the last three runs, ``CorridorPriorityApp`` listens for position reports
from emergency station 501. When its position, heading and age qualify,
the application asks the next signals to start their yellow phase.
Look for two ``priorityRequested`` samples at about 1.0605 s. One message
triggered both requests. ``SumoScenarioManager`` sent them to SUMO at
1.1 s. The side roads showed yellow at 1.2 s and the main road had green
at 3.2 s. The controller listening for absent station 999 recorded zero
requests. The fixed program has no priority controller or request counter.

The six commands above stop at 15 s, while cars are still travelling.
Run the trip comparison from the repository root to extend each run to
60 s, add two runs with reception blocked and collect all 20 trips.

.. code-block:: sh

   out=$(mktemp -d)
   RODAS_MODE=release python3 tests/misc/sumo/check-intersections.py "$out"
   python3 showcases/wireless/itsg5/sumo/plot_intersections.py "$out" \
       --output "$out/intersection-results.png"

.. figure:: ../sumo/intersection-results.png
   :alt: Slowing on the west approach reduces time waiting at the light. Emergency priority shortens one trip but delays both crossing cars.

   The six main runs with embedded SUMO 1.25.0. The direct and radio
   advice traces coincide in A. The west car spent more time approaching
   slowly and less time waiting (3.1 to 0.4 s in B). It still stopped once
   and took 31.6 s to complete the trip. In C, priority saved the emergency
   vehicle 15.1 s and cost each crossing car 15.2 s.

Check the two extra runs in ``trips.csv``. With reception blocked, the
cars followed the same trip and waiting times as under ordinary driving
and fixed signals respectively. These comparisons use a single arrival
pattern. See the `trip analysis and 3D views <https://github.com/mgonzalezlopezudc/rodas/tree/main/showcases/wireless/itsg5/sumo>`__.

What shadow does a truck cast?
------------------------------

.. code-block:: sh

   cd showcases/wireless/itsg5/coverage
   rodas --release -u Cmdenv -c General -r 0..3
   python3 plot.py results

``SumoPhysicalEnvironment`` places a car or truck on the same trajectory.
``SumoCoverageProbe`` computes power from a fixed 5.9 GHz source at 3,731
grid points. Each point has its own clear reference at 0.05 s.

.. figure:: ../coverage/coverage.png
   :alt: Attenuation maps at three times for car and truck bodies in sparse and dense traffic.

   Read down the first column at 0.85 s. In sparse traffic, 354 positions
   lose power with the car and 1,298 with the truck. Read across to see
   the shadow move. The counts measure attenuation, not failed packets.

The truck is an illustrative solid metal body. This probe omits
interference, diffraction and multipath. See the
`coverage study <https://github.com/mgonzalezlopezudc/rodas/tree/main/showcases/wireless/itsg5/coverage>`__
for the geometry and threshold counts.

Where did the braking delay occur?
-----------------------------------

Use the `interactive replay instructions <https://github.com/mgonzalezlopezudc/rodas/tree/main/showcases/wireless/itsg5/replay>`__
to follow one warning through the vehicle. In the recorded ``Domain`` run
the warning starts at 810 ms. The gateway writes a FlexRay buffer and
the actuator accepts the command at 812.146 ms. SUMO takes the queued
request at 900 ms. The first lower speed appears at 1,000 ms.

.. figure:: ../replay/connected.png
   :alt: Vehicle position, network events and the following car's speed share a time cursor.

   Select the warning and move the cursor from the actuator to the speed
   plot. The parallel Ethernet monitor confirms a separate copy. Only
   the actuator path controls this vehicle.
