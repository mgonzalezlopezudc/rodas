ITS-G5 vehicle and roadside communication
=========================================

Pause the roadside warning at 0.8 s and follow the two orange arrows
leaving the roadside unit (RSU), a fixed station beside the road. They
end at the cars whose applications accepted the warning. They do not
show the relay that carried the warning to those cars. Packet captures
provide the individual radio hops and let you reconstruct that path.

Imagine a following car approaching a vehicle that has braked ahead. It
needs timely information about the road and, if its application decides
to act, a way to turn that information into a speed request. This course
follows those stages separately, from position reports and warnings to
radio delivery and the traffic response. The scenarios later in the course
use different roads and hazards, so their numerical results belong to
their own configurations.

ITS-G5 lets a vehicle exchange messages directly with nearby vehicles
and roadside units. Try the first four studies on a 10 MHz channel at
5.900 GHz, then add moving traffic to see how a message can change a
trip.

* **Awareness** — How often does a moving car announce its position?
* **Road warning** — Why does a relay forward a warning its own
  application never accepts?
* **Access profiles** — Can a vehicle with an older radio decode a
  newer vehicle's messages?
* **Congestion control** — Where do the missing packets go when a
  sender has to limit its time on air?
* **Road traffic** — Which traffic light applies to the car, and what
  happens to its trip when it slows down early?
* **A Coruña** — Which position reports can a second receiver hear
  around the corner in Praza de Pontevedra?
* **A Coruña in 3D** — Can a receiver hear a car hidden from the camera?
  Do two visible arcs mean both stops heard the latest report?

.. toctree::
   :maxdepth: 1

   cam
   denm
   profiles
   congestion
   road-studies
   ../acoruna/doc/index
   ../acoruna3d/doc/index

Use the :doc:`extended INET build </COMPATIBILITY>` for these comparisons.
Run the commands from ``showcases/wireless/itsg5``. They use release
libraries for both INET and RODAS, as in the
:doc:`release build instructions </README>`.
Use TShark for packet captures and ``opp_scavetool`` for counters.

How to read a station
---------------------

Open an ``ItsStation``. Trace a warning down the sender's stack and
back up the receiver's. At each step ask what would prevent delivery.

.. container:: message-path radio-path

   From a service to the air

   #. **Facilities** An application service decides when to issue a warning.
   #. **BTP** The Basic Transport Protocol identifies the receiving service by port.
   #. **GeoNetworking** The router selects where to forward the packet.
   #. **Radio** ``ItsG5Interface`` selects a transmission format and competes for airtime.

   A relay can decode a frame and forward the warning without delivering
   it to its own application. Check the destination area before counting
   that relay as a recipient.

The first four studies use INET mobility and unsigned messages. Start
with :doc:`cam` to learn what a neighboring vehicle reports, then follow
a hazard through :doc:`denm`.

For live traffic, see :doc:`road-studies` and the
:doc:`motorway study <../highway/doc/index>`.

Following a packet in 2D
------------------------

Run the roadside warning and pause near 0.8 s. The ring marks the station
that issued the most recent message. An arrow appears only when a receiving
service accepts a copy. Hover over the arrow for the packet tree ID and
the submission and reception times. Copies of one submission share a tree
ID, even across forwarding hops.

.. code-block:: sh

   rodas --release -u Qtenv -c DenmGeoBroadcast -r 0

.. figure:: figures/denm-exchange.png
   :align: center
   :alt: Two orange arrows from the roadside unit show delays of 0.663 and 1.079 ms.

   One warning, two acceptances. The relay forwards the packet outside
   the destination area, so it has no acceptance arrow. See :doc:`denm`
   for the individual radio hops.

Choose ``DenmLayers`` to see why the relay has no orange arrow. The olive
links show physical reception and the cyan links show MAC delivery. A gold
ring marks the latest GeoBroadcast forwarding dispatch. The link displays
include other traffic between these stations. Use the packet captures in
:doc:`denm` to identify a specific hop.

Try a prediction before inspecting the captures. If the relay receives a
warning on the radio but lies outside the destination area, will the orange
application arrow end there? It will not. Forwarding and local acceptance
are separate decisions in this configuration.

The counters separately accumulate service submissions and matched
receptions. Repeating a warning can increment submissions without a new
acceptance. The displayed delay includes waiting for transmission and
forwarding.
Curved arrows separate overlapping messages on screen, and their
endpoints follow the moving vehicles. Their shape does not describe the
physical radio path.

Try ``CamMoving`` for teal position reports. In ``sumo/``, run
``rodas --release -u Qtenv -f intersection.ini -c IntersectionVisualized -r 0`` with
SUMO installed. Blue arrows show lane maps (MAPEM) and purple
arrows show signal phase and timing (SPATEM). Try ``CorridorPriorityVisualized``
in the same INI file or ``Profile1Visualized`` in ``omnetpp.ini``. In
``highway/``, select ``HighwayEmbeddedVisualized`` and pause near 4.28 s in the
2D module view. These opt-in configurations leave module numbering in
the original SUMO experiments unchanged.

Each service keeps the last 512 submissions and displays up to eight
recent origin–receiver pairs. To count a reception, the display needs a
matching submission in that history and an origin still present in the
simulation.

Arrows fade after 450 ms of simulation time (200 ms on the motorway).
The count stays put. A loop means the endpoint icons overlap. Adjust
labels, persistence and visibility with
``*.exchangeVisualizer.displayDelays``,
``*.exchangeVisualizer.fadeOutTime`` and
``*.exchangeVisualizer.displayExchanges``. To limit one service, set for
example ``*.exchangeVisualizer.cam.maxExchanges = 4``. The separate
``Load`` benchmark bypasses the facilities services.

3D views in Qtenv
-----------------

Use OMNeT++ with Qtenv and OpenSceneGraph, INET with OSG enabled and
RODAS built against that INET tree. From ``osg/``, launch the moving
vehicle and select the 3D view in the network inspector.

.. code-block:: sh

   rodas --release -u Qtenv -c CamMoving-3D --result-dir=results/3d

See ``osg/omnetpp.ini`` for the available ``-3D`` variants. The CAM and DENM
views animate radio transmissions. The packet captures and results show
which stations received and processed the messages.

.. figure:: media/cam-moving-3d.png
   :align: center
   :alt: Three vehicles and a roadside mast on a straight road in Qtenv 3D.

   The moving CAM scenario uses the same station positions and mobility as the canvas.

The topology figures were exported from the Qtenv network canvas at
startup. To export your own view, right-click the canvas and choose
**Export to Image**. After running the road configurations at seed set 0,
regenerate their plots by running ``python plot_itsg5.py`` in the showcase
directory. The congestion control page provides the command for its plot.

The configurations are in :download:`omnetpp.ini <../omnetpp.ini>`.
The road scenarios share :download:`ItsG5Road.ned <../ItsG5Road.ned>`
and the load replay uses :download:`ItsG5Load.ned <../ItsG5Load.ned>`.
The road plots use :download:`plot_itsg5.py <../plot_itsg5.py>`.

Tracing packet decisions
------------------------

To follow both CAM and DENM traffic, save the following as ``trace.ini``
in the showcase directory.

.. code-block:: ini

   include omnetpp.ini

   [Config Trace]
   extends = Profile1
   **.cam.cmdenv-log-level = detail
   **.denm.cmdenv-log-level = detail
   **.btp.cmdenv-log-level = detail
   **.router.cmdenv-log-level = detail
   **.wlan.dcc.cmdenv-log-level = detail
   **.wlan.mac.hcf.cmdenv-log-level = info
   **.cmdenv-log-level = off

Include event numbers, simulation times and module paths in the trace.

.. code-block:: sh

   rodas --release -u Cmdenv -f trace.ini -c Trace -r 0 \
       --cmdenv-express-mode=false --cmdenv-event-banners=false \
       '--cmdenv-log-prefix=[%l] event=%e time=%t module=%M: '

Match ``treeId`` across layers to follow copies of one packet. The DENM
action identifier and reference time associate repeated submissions
with an event and version. The GeoBroadcast source address and sequence
number identify one submission across relays. Detail logging also shows
BTP decisions, congestion samples and packet drop reasons.


In ``Trace`` at seed set 0, search for ``action=100/0``. The roadside
service submitted it at 0.750000 s. The vehicle accepted it at 0.750689 s
and the receiver at 0.751092 s. Look up the ``treeId`` on the submission
line in your own log. The numeric ID can change when the network changes.
