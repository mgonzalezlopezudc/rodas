How a motorway warning changes vehicle speed
============================================

The gantry sends a warning to traffic **upstream**. A car passing right
under it can hear the message and drive on. A car beyond the bridge can
be out of direct radio range and still slow down. The warning names a
stretch of road, and vehicles can relay it back toward that stretch.

Compare ``HighwayProfile1`` with ``HighwayNoHazardResponse``. Six
vehicles accept the warning in each run. Only the first lets them
request a lower speed. Start with the roadside unit (RSU), then match
each vehicle's warning counter to its speed request and subsequent speed
trace.

.. figure:: response.svg
   :alt: Traffic positions influence radio reception and forwarding. Accepted warnings can change the next speed request and later vehicle positions.

   Follow the arrows clockwise. Changing a speed can also change the
   next radio link, so packet counts later in the two runs may differ.

.. contents:: Experiments
   :local:
   :depth: 2

Find the sender and the target area
-----------------------------------

.. figure:: media/qtenv-3d-overview.png
   :align: center
   :alt: Panoramic 3D Qtenv view of the motorway interchange with expanding ITS-G5 radio wave rings across the concrete overpass and metered on-ramp.

   Panoramic 3D view (``ViewOverview``) at ``t ≈ 4.250857 s`` during multi-hop
   GeoBroadcast DENM dissemination across the motorway overpass.

Run the :download:`network <../ItsG5Highway.ned>` with the
:doc:`extended framework </COMPATIBILITY>` and OpenSceneGraph enabled.
Use the :download:`configuration file <../omnetpp.ini>` to locate the
following landmarks on the 700 m road.

* At x = 130 m the ramp signal controls entry to the eastbound lanes.
  ``rampRsu`` reports its state.
* At x = 340 m the overpass piers obstruct some radio paths.
* At x = 505 m ``hazardRsu`` reports the hazard. The warning covers a
  rectangle from x = 140 to 360 m. A vehicle near the gantry can hear
  the radio and still be outside this area.

.. figure:: media/highway-topology-map.png
   :align: center
   :alt: The gantry at 505 m sends via a sedan to a patrol car inside the 220 m by 30 m warning area. A bridge crosses the road at 340 m.

   The arrows sketch the first two radio hops toward the orange
   rectangle. The vertical scale is enlarged to separate the lanes.
   See :download:`highway_env.xml <../highway_env.xml>` for obstacle
   materials and :download:`highway.net.xml <../highway.net.xml>` for
   lane geometry.

``SumoNodeManager`` equips 18 vehicles with radios. Four other cars
participate only in traffic. ``SumoPhysicalEnvironment`` includes both
groups as moving obstacles. SUMO positions are measured east and north.
``AttachedMobility`` places the antenna 2.65 m behind the front bumper and
1.57 m above the road. GeoNetworking uses the vehicle position.

Can the radio path cross an obstacle?
-------------------------------------

``DielectricObstacleLoss`` uses the volumes along the direct path to
compute attenuation. The static volumes come from
:download:`highway_env.xml <../highway_env.xml>`. Inspect the intersection
segments below to see where material can affect a link.

.. figure:: media/qtenv-3d-overpass-waves.png
   :align: center
   :alt: Close-up 3D view of the concrete highway overpass with concentric cyan ITS-G5 wave rings and spheres propagating over moving vehicles.

   Close-up of the concrete overpass (``ViewOverpass`` at ``t ≈ 4.250857 s``)
   with ``MediumOsgVisualizer`` configured for ``signalShape = "both"``.

.. figure:: media/qtenv-3d-obstacle-rays.png
   :align: center
   :alt: 3D view of the concrete overpass piers and acoustic barriers showing crimson DielectricObstacleLoss intersection chords passing through the median pier.

   ``TracingObstacleLossOsgVisualizer`` (``ViewObstacleRays`` at
   ``t ≈ 4.250857 s``) drawing crimson line-of-sight penetration segments through
   the concrete median overpass pier and acoustic barriers.

At 1.26 mW transmit power and −85 dBm sensitivity, switching off
obstacle loss in ``HighwayNoObstacles`` increases total receptions of
Cooperative Awareness Messages (CAMs) from 4,484 to 4,511. The difference
of 27 combines all obstacles. To attribute a change to a particular
pier or truck, isolate that object and compare the affected links.

Why do some cars report more often?
-----------------------------------

``CamService`` checks for a change in heading above 4°, displacement
above 4 m or a speed change above 0.5 m/s. The generation interval
ranges from 100 ms to 1 s. The two fixed roadside stations report every
500 ms. The delay between creating a report and starting its radio
transmission can vary, so two successive transmissions can be closer
together than two motion checks.

.. figure:: media/cam-kinematics.png
   :align: center
   :alt: Three speed traces above the intervals between consecutive CAM transmission starts. The ramp car has a gap of 800 ms and one motorway car has a gap of only 25 ms.

   Match each color across the two panels. A high point in the lower
   panel means a **longer** wait between reports. For ``ramp0`` the
   longest gap is 800 ms. For ``eb_platoon0`` it is 300 ms.

Look closely at ``eb_relay0`` (``vehicle[5]``) just after 4 s.
``camGenerated`` records two reports at 4.072063 and 4.172063 s,
100 ms apart. Both are waiting before the first starts transmitting.
``camTransmitted`` records their starts at 4.177193 and 4.202409 s,
only **25.216 ms apart**. The first report waited longer than the
second. The motion check interval stayed at 100 ms.

In 16 s, the 18 equipped vehicles and two roadside units send 1,174
CAMs. One broadcast can reach several stations. The **4,484 receptions**
sum those deliveries, including 227 at ``hazardRsu`` and 315 at ``rampRsu``.

Trace one warning to the brakes
-------------------------------

At 3 s, ``DenmEventSource`` triggers a Decentralized Environmental
Notification Message (DENM). ``DenmService`` repeats the warning every
250 ms for 2 s. The event stays valid for 8 s and expires at 11 s.
The rectangle has half-length 110 m and half-width 15 m, centered at
(250, −3) m. See :doc:`../../doc/denm` for a shorter forwarding example.

.. figure:: media/qtenv-3d-hazard-gantry.png
   :align: center
   :alt: 3D view looking east toward the overhead steel VMS hazard gantry, emergency breakdown bay with parked hazard vehicle and cones, and propagating blue ITS-G5 wave.

   Overhead VMS hazard gantry (``ViewHazardGantry`` at ``t ≈ 4.500429 s``) near
   the emergency breakdown bay while westbound relay traffic forwards DENM
   warnings upstream.

Follow sequence 5, submitted at 4.250 s. The gantry capture records a
unicast to ``wb_sedan0`` at 4.250248 s. The sedan forwards toward
``wb_patrol0``. Inside the rectangle, a station can both deliver the
warning locally and rebroadcast it to neighbors. The remaining hop limit
decreases at each forwarding step.

``DenmHazardResponseApp`` listens to ``DenmService``. In the response run
it asks ``SumoMobility`` for 16.67 m/s (about 60 km/h). Look for
``hazardReactionTriggered`` between 4.250663 and 4.265054 s. Those times
mark **requests**. Use ``vehicleSpeed`` to see when SUMO actually slows
each vehicle. Expiry releases the speed constraint.

.. figure:: media/denm-closed-loop-braking.png
   :align: center
   :alt: Six speed requests over 14.4 ms. Speed falls towards 16.67 m/s for vehicles acting on the warning.

   The upper panel shows when each vehicle requested a lower speed.
   The first request comes from ``wb_patrol0`` (``vehicle[8]``).
   Read the horizontal axis in milliseconds from that request and
   the labels in seconds from simulation start. The lower panel
   follows four of those vehicles over seconds.
   Compare each solid line with its dashed control, then look for
   acceleration after 11 s.

Which ramp signal does a driver see?
------------------------------------

``SumoIntersectionStateProvider`` combines SUMO's live signal state with
:download:`the ramp map <../ramp_intersection.xml>`. ``MapemService``
broadcasts the lane map (MAPEM) once a second on BTP-B port 2003.
``SpatemService`` broadcasts phase and timing (SPATEM) ten times a second
on port 2004. ``IntersectionObservationApp`` on each ramp car matches its
approach to the signal group and records the latest usable phase.

.. figure:: media/qtenv-3d-ramp-meter.png
   :align: center
   :alt: 3D view of the metered on-ramp showing the blue sedan approaching a green traffic signal under the roadside RSU cantilever radiating cerulean SPATEM waves.

   Metered on-ramp (``ViewRampMeter`` at ``t ≈ 3.300000 s``) with
   ``SumoTrafficLightOsgVisualizer`` showing the live green signal aspect while
   ``rampRsu`` radiates a ``SPATEM`` wave over approaching vehicle ``ramp0``.

.. figure:: media/ramp-spatem-observation.png
   :align: center
   :alt: Three ramp vehicles observe the signal at different times. The lower panel shows how old each usable report is, in milliseconds.

   Follow ``ramp0`` (``vehicle[7]``) first. Its observer reports red
   (3), then green (6) at 3.10019 s, yellow (8) at 9.10019 s and
   red again at 11.10019 s. A phase of −1 means the observer has
   no usable indication. The curves show what each car learned from
   received messages. The phases often coincide, so the lines overlap.

Use ``movementObservationAge`` to check how old the information was
when the observer reported it. The oldest usable sample for ``ramp0``
was 50.568 ms old. For ``ramp1`` and ``ramp2`` the maximum was about
25.424 ms. The signal program can change before a car learns of it.

The ramp unit sends 16 maps and 160 phase messages. The vehicles
receive 72 and 694 copies respectively. As with CAMs, one broadcast
can contribute a reception at several vehicles.

Compare the radio profiles and SUMO backends
--------------------------------------------

Use the roadside counts to check compatibility. They already contribute to the
total CAM receptions. Compare the number of warnings the cars accepted with
the number of speed requests they made. All counts cover 16 s of run 0 with
OMNeT++ seed set 0 and SUMO seed 42.

.. figure:: media/profiles-and-obstacles.png
   :align: center
   :alt: Roadside reception falls to zero for native NGV car transmissions in the mixed network. Disabling obstacle loss increases the number of decoded reports at nine cars.

   The left panel compares five radio configurations. The shorter bars
   count the roadside share of all receptions. The right panel shows
   which vehicles gained receptions when obstacle loss was disabled.
   The table also includes the two controls for vehicle response and
   the SUMO backend.

.. list-table:: Messages and speed requests in 16 seconds
   :header-rows: 1
   :widths: 24 12 12 12 12 12 16

   * - Configuration
     - CAM Gen/Tx
     - CAM Rx (Total)
     - RSU CAM Rx
     - DENM Rx
     - Hazard Reactions
     - MAPEM / SPATEM Rx
   * - ``HighwayProfile1`` (TraCI)
     - 1,174
     - 4,484
     - 542
     - 6
     - 6
     - 72 / 694
   * - ``HighwayProfile2`` (11bd NGV)
     - 1,174
     - 4,484
     - 542
     - 6
     - 6
     - 72 / 694
   * - ``HighwayMixed`` (``NON_NGV_10``)
     - 1,174
     - 4,484
     - 542
     - 6
     - 6
     - 72 / 694
   * - ``HighwayMixedNgvControl``
     - 1,171
     - 3,989
     - **0**
     - 6
     - 6
     - 72 / 693
   * - ``HighwayNoHazardResponse``
     - 1,182
     - 4,159
     - 579
     - 6
     - **0**
     - 69 / 682
   * - ``HighwayNoObstacles``
     - 1,174
     - **4,511**
     - 542
     - 6
     - 6
     - 71 / 694
   * - ``HighwayEmbedded`` (libsumo)
     - 1,174
     - 4,484
     - 542
     - 6
     - 6
     - 72 / 694

Compare ``HighwayMixed`` with ``HighwayMixedNgvControl``. The older
profile 1 roadside radios receive 542 position reports when profile 2
cars use the compatible ``NON_NGV_10`` format. They receive zero when
the cars send native next-generation vehicular (NGV) frames. The newer
radios can still receive the older roadside warning.

``HighwayEmbedded`` runs SUMO in the same process. Its totals match
``HighwayProfile1``, which connects to SUMO over TraCI. Equal totals
alone cannot establish identical event timing.

Should the sender generate fewer reports?
-----------------------------------------

At 4 s, ``backgroundLoad`` starts offering 5,000 packets of 1,200 bytes
at 1.5 ms intervals. Compare the fraction of time the channel is busy
(CBR) with the gap between CAM generation and transmission. Decentralized
congestion control (DCC) can delay a packet at the interface. Feedback
also lets the application change how often it creates one.

.. figure:: media/congestion-dcc-feedback.png
   :align: center
   :alt: Channel occupancy at one vehicle and total reports generated and transmitted with three congestion policies.

   The left panel follows ``eb_platoon0``. The bars on the right count
   reports across all stations. Observe the gap within each pair of bars.

.. list-table:: CAM counts across all stations over 16 s
   :header-rows: 1

   * - Configuration
     - Generated
     - Transmitted
     - Receptions
   * - ``HighwayCongestionDccOff``
     - 1,180
     - 1,169
     - 3,324
   * - ``HighwayCongestionDccOn``
     - 1,571
     - 1,193
     - 3,346
   * - ``HighwayCongestionCamFeedback``
     - 930
     - 917
     - 2,610

The busy ratio at ``eb_platoon0`` stays near 89% from the sample at
4.1 s through 6.3 s in all three runs. The vehicle moves along the
road while the interfering transmitter stays at x = 250 m. A low
reading later in the trip describes the channel at that car. The
source continues offering packets until about 11.5 s.

Check ``backgroundLoad.endpoint`` separately. In
``HighwayCongestionDccOff``, it submits 5,000 packets and transmits
3,969. The MAC records 1,031 expired packets. Disabling DCC still
leaves the 100 ms queue lifetime in place.

With vehicle DCC alone, 378 generated reports never transmit within the run.
With application feedback the gap falls to 13, and fewer reports reach
receivers overall. To judge how well vehicles can track one another,
also measure the age of the last report at each receiver.

Reproducing the Showcase
------------------------

Start at the repository root. The camera presets require Qtenv. Use the
loop for numerical results. The road inputs are already built.

.. code-block:: sh

   cd showcases/wireless/itsg5/highway

   # Interactive 3D OpenSceneGraph presets (SUMO must be installed)
   rodas --release -u Qtenv -c ViewOverview -r 0
   rodas --release -u Qtenv -c ViewOverpass -r 0
   rodas --release -u Qtenv -c ViewRampMeter -r 0
   rodas --release -u Qtenv -c ViewHazardGantry -r 0
   rodas --release -u Qtenv -c ViewObstacleRays -r 0

   # Headless release batch run of all experimental configurations
   for cfg in HighwayProfile1 HighwayProfile2 HighwayMixed HighwayMixedNgvControl \
              HighwayNoHazardResponse HighwayNoObstacles HighwayEmbedded \
              HighwayCongestionDccOff HighwayCongestionDccOn HighwayCongestionCamFeedback; do
       rodas --release -u Cmdenv -c "$cfg" -r 0
   done

   # Regenerate Matplotlib figures (inside the OMNeT++ Python environment)
   python3 plot_highway.py

   # Optional: rebuild the SUMO road network
   netconvert --node-files highway.nod.xml --edge-files highway.edg.xml \
       --connection-files highway.con.xml --tllogic-files highway.tll.xml \
       --offset.disable-normalization true --no-turnarounds true \
       --write-metadata false --output-file highway.net.xml

Inspect the PCAPNG traces from ``hazardRsu`` and ``rampRsu`` in
``HighwayProfile1``. The ``frame.time_epoch`` field gives the capture
time in simulation seconds.

.. code-block:: sh

   # Inspect the DENM seq_num=5 emission from hazardRsu (simtime t = 4.250248 s)
   tshark -n -r results/HighwayProfile1-hazard.pcapng \
       -Y 'geonw.ch.htype == 0x41 && geonw.seq_num == 5' \
       -T fields -e frame.time_epoch -e wlan.sa -e wlan.da \
       -e geonw.bh.rhl -e geonw.seq_num -e btpb.dstport -e its.messageId

   # Inspect MAPEM (port 2003, msgId 5) and SPATEM (port 2004, msgId 4) on rampRsu
   tshark -n -r results/HighwayProfile1-ramp.pcapng \
       -Y 'btpb.dstport == 2003 || btpb.dstport == 2004' \
       -T fields -e frame.time_epoch -e wlan.sa -e wlan.da \
       -e btpb.dstport -e geonw.ch.htype -e its.messageId | head -n 12
