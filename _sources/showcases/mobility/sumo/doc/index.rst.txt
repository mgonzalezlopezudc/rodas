Road Traffic and Wireless Communication with SUMO
=================================================

A roadside unit broadcasts a traffic light’s state at 135 ms and a car
receives it about 82 µs later. At the 200 ms traffic update the car still
has the same speed as in the control run. At 300 ms its speed differs.
Follow the message, response and traffic steps to explain the delay.

Eclipse SUMO is a microscopic traffic simulator. It represents individual
road users, their routes and the road network. A route selects a sequence
of road segments, while lanes and signal connections determine how a
vehicle can move through a junction. RODAS connects these movements to
OMNeT++ so that a radio packet can influence a later traffic update.

Start with **roadside telemetry** to measure radio coverage. Use the
**signal advisory** to distinguish receiving a message, acting on it and
seeing a change in traffic. These examples use ordinary Wi-Fi and UDP.

Running the showcases
---------------------

Use the :doc:`extended release build </README>` for these comparisons.
The Traffic Control Interface (TraCI) connects RODAS to a separate SUMO
process. Embedded SUMO runs in the simulator process instead. RODAS links
both C++ libraries, and the same traffic experiment can select either
backend. See :ref:`ug:cha:sumo` for the timing model.

The runs used SUMO 1.25.0, OMNeT++ seed set 0 and SUMO seed 42. Start
in ``showcases/mobility/sumo``. Use ``-u Qtenv`` to watch a simulation
or ``-u Cmdenv`` to record results without opening a window.

Roadside telemetry
------------------

Can the roadside unit hear each car for the entire trip? Compare the
application's receive count with the total number sent. A blue arrow
only confirms a link-layer reception.

:ned:`SumoScenarioManager` advances traffic and publishes a snapshot of
the vehicles at each step. A snapshot holds positions and speeds at
one instant. The network uses those positions until the next step.

.. code-block:: sh

   (cd roadside && rodas --release -u Qtenv -c General)
   (cd roadside && rodas --release -u Cmdenv -c Embedded)

:ned:`SumoNodeManager` creates a Wi-Fi host for each car as it enters and removes
the host when the car arrives. Its antenna follows the pose read by
:ned:`SumoMobility`. Each host broadcasts UDP telemetry every 500 ms, and a
fixed roadside unit listens on the telemetry port. The blue arrows show
recent successful link-layer receptions as the cars pass the receiver.
Pause around 6.5 s to see both links.

Predict what happens after a car leaves the useful radio range. The host
continues sending while its trip lasts, but those transmissions need not
reach the roadside application. A link arrow and the application counter
help locate different parts of that path.

Together the two vehicles send 40 broadcasts in 14 s. The roadside application
receives 22, with 11 from each vehicle. Delivery starts at a vehicle position
of 45 m and ends at 95 m in these runs. Compare ``General`` with ``Embedded``
to get the same vehicle entries, exits, transmission times, and deliveries
with either backend.

The receive count is recorded in ``roadsideUnit.app[0]`` under
``packetReceived:count``.

Building shadow
---------------

.. code-block:: sh

   (cd shadowing && rodas --release -u Qtenv -c General)
   (cd shadowing && rodas --release -u Qtenv -c BuildingShadow)

The two configurations retain the routes, hosts and packet schedule from
the roadside experiment. This makes the added building the feature to
examine when comparing their counts. ``BuildingShadow`` loads the
warehouse footprint as an 8 m cuboid. :ned:`IdealObstacleLoss` blocks the radio path when the line
between a vehicle and the roadside antenna intersects the cuboid.

The roadside application receives 22 of 40 packets with a clear path
and 12 of the same 40 with the warehouse. Each vehicle loses five
packets at positions 60, 65, 70, 75 and 80 m. After a vehicle passes
the building, its path clears and delivery resumes. This comparison
uses an ideal all-or-nothing obstruction model.

Signalized intersection
-----------------------

.. code-block:: sh

   (cd crossing && rodas --release -u Qtenv -c General)
   (cd crossing && rodas --release -u Qtenv -c NoSignalOverlay)

Two cars approach a four-way junction from perpendicular roads.
:ned:`SumoTrafficCanvasVisualizer` draws a top-down icon for each car, and
:ned:`SumoTrafficLightCanvasVisualizer` draws three-lamp signals by the road
approaches and WALK or WAIT indicators by the crosswalks. Watch the
eastbound car stop around 4.4 s.
Its light turns green at the 13.1 s simulation step, and the car proceeds through
the intersection.

The SUMO route file also contains a pedestrian named ``walker``.
``NoSignalOverlay`` hides the signals while the same traffic runs. Set
``*.lightVisualizer.displaySignalHeads = false`` to see the individual
movement arrows. With signal heads enabled, an approach whose turns have
separate signal indices also uses arrows.
The network uses SUMO
`sidewalks, walking areas, and crossings <https://sumo.dlr.de/docs/Simulation/Pedestrians.html>`__.

Pedestrian markers and beacons
------------------------------

.. code-block:: sh

   (cd crossing && rodas --release -u Qtenv -c PedestrianMarkers)
   (cd crossing && rodas --release -u Qtenv -c PedestrianBeacon)
   (cd crossing && rodas --release -u Cmdenv -c PedestrianBeaconNoDelivery)

In ``PedestrianMarkers``, an orange pedestrian icon appears for ``walker`` at 1.1 s.
At 20 s the marker is stopped in the waiting area. At 26.1 s it enters the
controlled crossing, and at 44.1 s it disappears when ``walker`` arrives.
The canvas uses SUMO lane widths and junction shapes to draw the road
surface, with lighter sidewalks and striped crossings. Set
``*.roadVisualizer.displayRoadSurfaces = false`` to inspect lane centerlines.

The crossing uses the overhead car image so the nose points along the
SUMO heading. For a larger car, set
``*.trafficVisualizer.vehicleIcon = "automotive/realistic/vehicle_l"``.
For a network host, use the display string's size tag instead, for example
``@display("i=automotive/realistic/roadside;is=l")``.

In ``PedestrianBeacon``, a blue-tinted pedestrian represents the ad hoc Wi-Fi
host that follows ``walker``. This side view stays upright as the walker turns.
The host broadcasts one UDP beacon at 1.135 s
from the 1.1 s pose. A fixed roadside unit on channel 1 receives it before
the next SUMO tick at 1.2 s. In ``PedestrianBeaconNoDelivery``, the roadside unit listens
on channel 6. The pedestrian still transmits, and the roadside unit
receives no beacon. The pedestrian, vehicle, and signal traces are the
same in the three configurations. To use the in-process backend, append
``'--*.sumoManager.backend="embedded"'``.

Signal advisory
---------------

.. code-block:: sh

   (cd crossing && rodas --release -u Qtenv -c SignalAdvisory)
   (cd crossing && rodas --release -u Cmdenv -c SignalAdvisoryNoResponse)
   (cd crossing && rodas --release -u Cmdenv -c SignalAdvisoryNoDelivery)

Follow three stages in order. ``SumoSignalAdvisorySender`` broadcasts
the signal state at 135 ms. ``SumoSignalAdvisoryReceiver`` evaluates
the information and can request a speed change.
``SumoScenarioManager`` submits that request after a later traffic step.

.. figure:: advisory.svg
   :alt: Advisory sent at 135 ms, speed request submitted after the 200 ms step, first changed speed at 300 ms.

   Follow the top row from left to right, then the lower row back to
   the left. The two events at 200 ms occur in order at the same time.

Only ``northCar`` has a radio. ``eastCar`` stays in the simulation as
background traffic. To interpret the signal, ``northCar`` checks which
way it will cross the junction. If the advisory is fresh, the movement
has a green light and the car can reach the junction in time, it
requests 8.0 m/s for one second.

.. admonition:: Exercise · When can the car respond?

   The manager reads the traffic state at 200 ms and then submits the
   speed request. Which sample can first show its effect?

   The **300 ms** sample can first change. At 200 ms the state has
   already been read before the request is submitted.

Compare the two controls first. In the no-delivery run a different Wi-Fi
channel prevents reception. In the no-response run ``northCar`` receives
the message but leaves the driving to SUMO. At 300 ms the car is doing
8.52 m/s in both controls and 8.0 m/s with the response enabled.

The message takes about 82 µs to reach ``northCar`` in both runs with
reception. These results hold for both SUMO backends at seed set 0, SUMO
seed 42 and equipment seed 42. The speed change costs ``northCar`` 0.20
s over the trip, from 9.90 s in both controls to 10.10 s with the
response. It makes no stops. ``eastCar`` takes 21.90 s in all three
runs.

.. _sumo-qtenv-3d:

Viewing the crossing in 3D
--------------------------

Build OMNeT++ with Qtenv and OpenSceneGraph support (``WITH_QTENV=yes`` and
``WITH_OSG=yes``). Use an INET build with OSG and rebuild RODAS against it.
Use the ``3D scene`` button on the network inspector's toolbar to open the
3D view and the ``Module`` button to return to the canvas.
Run the following from the repository root. The earlier examples start
in ``showcases/mobility/sumo`` instead.

.. code-block:: sh

   make -j4 MODE=release
   cd showcases/mobility/sumo/osg/crossing
   rodas --release -u Qtenv -c PedestrianBeacon3D -r 0

``PedestrianMarkers3D`` shows the unequipped pedestrian. In
``PedestrianBeacon3D``, inspect the equipped pedestrian's host from its 3D
model. Pause after the traffic events at 1.1 s and 44.1 s to see the pedestrian
enter and leave. Check the south approach at 26.0 s and 26.1 s to see the
vehicle light turn green and the pedestrian indication switch to WALK.
Switch to 2D while paused to compare the same traffic snapshot.

The road surface is flat. The 3D and 2D renderers use the same SUMO positions
and signals. The 3D renderers read the snapshots and leave traffic and
wireless communication unchanged.

To inspect only the road geometry, run ``rodas --release -u Qtenv`` from
``showcases/visualizer/osg/sumoroads``. The visualizer reads the network
XML without starting a traffic session. The standalone library still
links both SUMO backends.

Regenerating the inputs
-----------------------

The runnable directories include the generated road networks and building
environment. To regenerate them with SUMO 1.25.0, run the following from
``showcases/mobility/sumo``.

.. code-block:: sh

   (cd roadside && netconvert --node-files road.nod.xml --edge-files road.edg.xml \
      --offset.disable-normalization true --write-metadata false --output-file road.net.xml)
   (cd crossing && netconvert --node-files crossing.nod.xml --edge-files crossing.edg.xml \
      --connection-files crossing.con.xml --offset.disable-normalization true \
      --sidewalks.guess true --crossings.guess true --no-turnarounds true \
      --tls.green.time 10 --tls.yellow.time 3 --write-metadata false --output-file crossing.net.xml)
   (cd shadowing && python3 ../../../wireless/sumobuildings/convert-buildings.py \
      building.poly.xml building.xml --id warehouse --height 8 --material concrete)

Edit the node, edge, and connection inputs to modify the SUMO network.
The generated files contain the lane geometry and signal link indices
used by the RODAS visualizers.

Does receiving a warning change the speed?
------------------------------------------

This separate example reverses the direction of the course’s running
brake-warning story. In ``hazardwarning`` the following car sends a UDP
warning to the car ahead at 135 ms. Keep that sender and receiver
assignment in mind when reading the logs. The two runs differ only in how the receiver responds.
From ``showcases/mobility/sumo``, run both and inspect the manager log.

.. code-block:: sh

   cd hazardwarning
   for c in General NoResponse; do
       rodas --release -u Cmdenv -c "$c" -r 0 --cmdenv-express-mode=false \
           --cmdenv-log-level=detail '--cmdenv-log-prefix=%t|%M|' > "$c.log"
       grep -E 'SUMO (sample|requested speed|set speed) lead ' "$c.log"
   done

Both receiving applications count one packet at 135.082 ms. Only
``General`` lets ``SumoHazardWarningApp`` request a 14.7 m/s limit. At
200 ms the manager first reads 15 m/s and **then** submits that request.
At 300 ms it reads 14.7 m/s, while the ``NoResponse`` sample remains at
15 m/s. Locate the speed just after the heading in each ``SUMO sample``
line to distinguish receipt from action.

Explore the other traffic configurations
----------------------------------------

Run ``rodas --release -u Qtenv -c General`` in each directory, then try
the named controls.

* **roads** — ``SumoRoadNetworkCanvasVisualizer`` draws the XML road
  geometry. Use this view to check coordinates before adding vehicles.
* **basic** — Two fixed hosts follow SUMO vehicles through ``SumoMobility``.
  Compare two broadcasts from ``lead`` with one reception at ``follow``.
  ``BackgroundTraffic`` adds a car without a radio. ``NoTrafficMarkers``
  hides the markers. Icon size distinguishes roles.
* **dynamic** — ``SumoNodeManager`` creates hosts as vehicles enter and
  removes them when they leave. Check the lifetime of each host around
  the single successful UDP exchange.
* **trafficlights** — A signal applies to a movement, a permitted turn
  or path through a junction. Watch two movements from the west share
  signal index 1 while the south approach uses index 0. At 1.8 s the
  west movements have permissive green and must yield to conflicting
  traffic. ``NoSignalOverlay`` turns off signal collection and display.

The `junction map <https://github.com/mgonzalezlopezudc/rodas/blob/main/showcases/mobility/sumo/trafficlights/README.md>`_
explains the shared signal index. To find out which snapshot can
reflect a speed request, :doc:`follow the update handler </developers-guide/ch-sumo>`.

The cars here exchanged UDP packets over Wi-Fi. Continue to
:doc:`/showcases/wireless/itsg5/doc/index` to see how a car can send
position reports to its neighbors and warnings to a geographic area.
