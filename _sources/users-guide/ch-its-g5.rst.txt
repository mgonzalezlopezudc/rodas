.. _ug:cha:its-g5:

.. _etsi-its-g5-vehicular-networking:

10. Reaching other cars with ITS-G5
===================================

.. figure:: figures/landscapes/its-g5.webp
   :alt: A roadside unit broadcasts a lane closure warning to cars approaching a
         maintenance truck on a coastal motorway.
   :align: center
   :width: 100%

Return to the first 248 µs of the braking experiment. The front
car sent a warning and two followers accepted it. How did the sender
know their addresses? It could broadcast without knowing either
one. What if a third car is around a bend, beyond direct radio range?

A vehicle can announce information to nearby listeners or address a
geographic region. A station outside that region might be just the
neighbor we need to carry a warning towards it. We will follow a
roadside warning for which one relay forwards the packet without
delivering it to its own warning service.

**ITS-G5** is a system for direct wireless communication in intelligent
transport systems. In these examples cars and **roadside units (RSUs)**,
fixed stations beside the road, share a 5.9 GHz channel. The software
that creates and interprets reports and warnings belongs to the
**facilities** layer. The messages we follow here are unsigned.

.. important::

   Stock INET 4.8.0 supports a limited profile 1. Use the
   :doc:`extended build </COMPATIBILITY>` for native access without
   association, full airtime admission and profile 2. The radio
   comparisons below assume that build.

.. _ug:sec:itsg5:theory:

What changes when stations move?
--------------------------------

Vehicles can pass through radio range before a conventional Wi-Fi
connection would be useful. Stations using :term:`OCB` (operation
outside the context of a basic service set) exchange frames on the
same channel without first joining an access point.

Two familiar radio impairments matter in different ways.

* **Delay spread.** Profile 1 uses IEEE 802.11p. With a 10 MHz
  channel its OFDM symbol lasts 8 µs, including a 1.6 µs guard
  interval. The guard accommodates delayed copies of a symbol.
* **Time variation.** At 30 m/s of relative radial motion, the
  Doppler shift at 5.9 GHz is about 590 Hz. A channel estimate made
  at the beginning of a long frame can age during transmission.
  Profile 2 adds IEEE 802.11bd next-generation vehicular (NGV)
  formats. Training symbols inside the frame, called **midambles**,
  provide further opportunities to estimate the channel.

Keep these physical motivations separate from the results of a
packet-level simulation. We can count deliveries with each format.
Those counts cannot tell us the estimation error of a particular
receiver.

.. container::
   :name: id1

   .. raw:: html

      <figure class="signal-chart" aria-label="How much of a symbol is guard time?">
        <p>How much of a symbol is guard time?</p>
        <div class="measure"><strong>20 MHz OFDM reference</strong><span>0.8 µs guard + 3.2 µs useful</span></div>
        <div class="track" aria-hidden="true">
          <span class="wait" style="--span: 10%"></span>
          <span class="work" style="--span: 40%"></span>
        </div>
        <div class="measure"><strong>10 MHz profile 1</strong><span>1.6 µs guard + 6.4 µs useful</span></div>
        <div class="track" aria-hidden="true">
          <span class="wait" style="--span: 20%"></span>
          <span class="work" style="--span: 80%"></span>
        </div>
        <p>Both rows use the same time scale. Halving the channel width doubles both intervals. A longer guard interval (striped) can accommodate greater delay spread. It does not specify the transmitter’s range.</p>
      </figure>

How often should a vehicle speak?
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

To tell its neighbors where it is going, a car sends a **Cooperative
Awareness Message (CAM)** with its position, heading and speed. If the
car is parked, another report a tenth of a second later may tell the
neighbors very little. For a moving car we can use distance traveled
as a reason to send.

In :doc:`the moving vehicle example </showcases/wireless/itsg5/doc/cam>`,
the car travels at 15 m/s and checks its motion every 100 ms. After
two checks it has moved 3 m, still short of the 4 m threshold. After
three it has moved 4.5 m and can trigger a report. A stationary car
can wait about a second between reports.

When many stations send frequent reports, channel access takes longer
and queued reports can become stale. **Decentralized congestion control
(DCC)** lets each station limit its own transmissions. The **channel
busy ratio (CBR)** measures the fraction of an observation interval
that the channel appears busy. Different stations may see different
ratios.

.. container::
   :name: id2

   .. raw:: html

      <figure class="route-map" aria-label="Why might a report be missing from the air?">
        <p>Why might a report be missing from the air?</p>
        <div class="path-label">Before a packet exists</div>
        <ol aria-label="Before a packet exists">
          <li>Measure channel use</li>
          <li>Adjust the minimum interval if feedback is on</li>
          <li>Decide whether to generate a report</li>
        </ol>
        <div class="path-label">After a packet enters the queue</div>
        <ol aria-label="After a packet enters the queue">
          <li>Read the access limits</li>
          <li>Wait for permission to send</li>
          <li>Transmit if the report is still eligible</li>
        </ol>
        <p>Count reports created at the application and frames sent at the radio separately. A gap in a radio trace alone cannot identify which decision caused it.</p>
      </figure>

Who should receive a warning?
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A CAM reports how a vehicle is moving at a particular instant.
A blocked lane is an event that
can persist long after a particular car has passed. A **Decentralized
Environmental Notification Message (DENM)** describes the event,
including its location and lifetime. The origin can repeat the
warning, update it or cancel it.

Look again at ``action=10/0`` in the braking trace. It names station
10 and event sequence number 0. A fresh transmission about that same
event may have a different network sequence number. Conversely, a
forwarded copy of one packet retains the packet identity used for
duplicate detection. To count hazards,
follow the action identifier. To follow a particular packet across
relays, match the GeoNetworking source address and sequence number.

The **GeoNetworking** layer chooses how the packet travels. Single-hop
broadcast (SHB) reaches immediate neighbors. Geographic broadcast
(GeoBroadcast or GBC) targets a region such as a circle or rectangle.
The next decision depends on where a receiving station is.

* Outside the region, a relay can send to a neighbor that makes progress
  toward it. Beacons provide position information for this choice.
* Inside the region, a receiver can deliver the warning to its local
  service and broadcast it to other stations. Duplicate checks and the
  remaining hop limit constrain forwarding.

.. figure:: /showcases/wireless/itsg5/doc/forwarding.svg
   :width: 100%
   :alt: The relay at 60 m forwards the warning. Only the stations at 120 and 180 m accept it locally.

   In the :doc:`three-hop example </showcases/wireless/itsg5/doc/denm>`
   the relay is outside the destination area. It forwards the packet
   without accepting the warning locally. The vehicle inside the area
   can both accept it and forward it.

Once a packet qualifies for local delivery, the **Basic Transport
Protocol (BTP)** uses a port to select the service. At a junction,
two services work together. An intersection map message (**MAPEM**)
associates lanes and paths through the junction with signal groups.
A signal phase and timing message (**SPATEM**) tells us the state
and timing of those groups. If group 3 has a green light, we still
need the map to know whether group 3 controls our turn.

.. _ug:sec:itsg5:overview:

ETSI ITS-G5 Modeling in RODAS
-----------------------------

Open ``ItsG5Road.ned`` in ``showcases/wireless/itsg5``. Vehicles and
roadside units use :ned:`ItsStation`. They share a radio medium and
a coordinate system that maps positions in metres to geographic
coordinates. Trace a service message down to the radio and back up
at a receiving station.

.. container:: message-path radio-path
   :name: id4

   One warning on its way to the radio

   #. **DENM service** Describe the event and its location.
   #. **BTP** Select destination port 2002.
   #. **GeoNetworking** Address a region and choose how to reach it.
   #. **Radio** Compete for access and transmit the frame.

   Read the path in reverse at a destination. A relay can make its
   forwarding decision in GeoNetworking before any local service sees a
   warning.

.. figure:: figures/itsg5_road.png
   :align: center
   :width: 82%
   :alt: A roadside mast followed by the relay, sending vehicle and receiver on a straight road.

   From left to right, the roadside station, relay, sending vehicle
   and receiver share one radio medium and one coordinate system.

The ``position`` module supplies location and time. The service passes
a message to ``btp``, which adds the port information. The ``router``
module runs GeoNetworking. The ``wlan`` interface selects a frame
format and competes for the channel. To trace the corresponding classes,
see :doc:`/developers-guide/ch-its-g5`.

.. _ug:sec:itsg5:access-profiles:

Access Layer Profiles (802.11p and 802.11bd NGV)
------------------------------------------------

Select ``wlan.profile`` on the station. The default channel index 4 is
centered at 5.900 GHz. The table gives the two radio choices and the
modules that measure local channel use.

.. list-table:: Comparison of ITS-G5 access profiles in RODAS
   :header-rows: 1
   :widths: 15 21 20 22 22

   * - Profile
     - Radio Mode Set
     - Default Bitrate
     - LLC / Framing
     - Busy Ratio Observer
   * - Profile 1 (``profile = 1``)
     - ``"p"`` (IEEE 802.11p, 10 MHz OFDM)
     - 6 Mbps
     - :ned:`Ieee80211LlcLpd` (LLC/SNAP, EtherType ``0x8947``)
     - :ned:`ItsG5LocalBusyRatio` (medium arrivals > −85 dBm)
   * - Profile 2 (``profile = 2``)
     - ``"bd"`` (IEEE 802.11bd, 10 MHz NGV)
     - 6.5 Mbps (MCS 1, QPSK)
     - :ned:`ItsG5Llc` (EPD for native NGV; LLC/SNAP for legacy)
     - :ned:`ItsG5RadioEnvironmentMeasurement` (100 ms radio states)

To reach profile 1 stations, set ``legacyGeoNetworking = true`` on
the profile 2 :ned:`ItsStation`. It then uses the legacy 10 MHz
format, including for packets it forwards. To see the effect on
delivery, compare ``Mixed`` with ``MixedNgv`` in the
:doc:`profile study </showcases/wireless/itsg5/doc/profiles>`.

In native NGV, extra training symbols (midambles) can occur every
4, 8 or 16 symbols. For group traffic in legacy format,
:ned:`ItsG5Tx` can send up to three additional copies separated by
short interframe spaces. :ned:`ItsG5Mac` suppresses duplicates.

The channel index selects a frequency. Stations on that channel still
compete to send. **Enhanced distributed channel access (EDCA)** gives
traffic queues different waiting and random backoff parameters. A
higher priority can improve a warning's chance of going first. It
cannot interrupt a frame already on the air or prevent collisions.

.. _id7:

Try this thought experiment. The warning needs a shorter wait than a
position report, but another station has already begun its report.
Which packet finishes first? On a shared channel with no collision,
the ongoing transmission finishes before the warning can start.

.. note::

   For Profile 1 channel busy ratio measurement (:ned:`ItsG5LocalBusyRatio`),
   configure :ned:`Ieee80211ScalarRadioMedium` with arrival filters disabled
   (``rangeFilter = ""``, ``listeningFilter = false``,
   ``macAddressFilter = false``, ``radioModeFilter = false``) so signals above
   −85 dBm are observed even during local transmission.

.. _ug:sec:itsg5:dcc:

Configuring Decentralized Congestion Control (DCC)
--------------------------------------------------

Your capture has fewer CAMs than you expected. A station could
have generated them and held them in its interface. Or the application
could have postponed generating them in the first place. In the
extended build we can separate these effects by following the busy
ratio back through three decisions.

1. Can the interface transmit now? With ``wlan.dccEnabled = true``,
   :ned:`ItsG5Dcc` enforces an off-time between transmissions, a 4 ms
   cap per exchange and an airtime budget of 30 ms in a rolling second.
2. Whose measurements count? With ``globalCongestionEnabled = true``,
   :ned:`GeoNetworking` combines information from its neighbors into
   ``globalChannelBusyRatio``. DCC can use this estimate even when the
   local channel seems quiet. Both settings are on by default.
3. Should the vehicle generate fewer position reports? With DCC active,
   set ``camCongestionFeedbackEnabled = true`` on :ned:`ItsStation`.
   :ned:`CamService` uses :par:`dccMinimumInterval` (100 ms by default)
   up to a busy ratio of 0.62. Above 0.62 the minimum increases
   linearly, reaching one second at 1.0.

.. figure:: figures/itsg5_cam_congestion_feedback.png
   :align: center
   :width: 86%
   :alt: Enabling feedback decreases mean transmissions from 189 to 155 in profile 1 and from 176.8 to 153 in profile 2.

   Across five seed sets, feedback reduced mean transmissions per
   25 s run from 189 to 155 in profile 1 and from 176.8 to 153 in
   profile 2. To distinguish reduced generation from queue
   expiry, compare the counters in the
   :doc:`congestion study </showcases/wireless/itsg5/doc/congestion>`.

.. _ug:sec:itsg5:geonet-btp:

Configuring GeoNetworking and BTP
---------------------------------

The router builds a 64-bit address from :par:`stationType` and the
interface MAC address. It tracks nearby stations in a location table.
Traffic classes 0, 1, 2 and 3 map to Wi-Fi user priorities 7, 5, 3 and
1 respectively.

In :ned:`ItsStation`, :ned:`Btp` uses :par:`localPorts` to direct
position reports to :ned:`CamService` (2001) and warnings to
:ned:`DenmService` (2002). Enable ``mapemEnabled`` to add intersection
maps on port 2003 and ``spatemEnabled`` to add signal timing on 2004.

.. _ug:sec:itsg5:facilities:

Configuring Facilities Services
-------------------------------

In ``ItsG5Road`` the following parameters select a 38 m circle and
start the roadside warning at 750 ms. The coordinates refer to the
network's geographic origin. Change both the map and the target
coordinates together if you move the scenario.

.. code-block:: ini

   *.roadside.eventSource.triggerTime = 750ms
   *.roadside.eventSource.latitude = 41.99910deg
   *.roadside.eventSource.longitude = -7.9981868deg
   *.roadside.eventSource.radius = 38m
   **.cam.generationEnabled = false

.. admonition:: Exercise · Which stations get an arrow?

   In ``DenmGeoBroadcast`` the road runs through the center of the
   destination circle near x = 150 m. Three receivers lie at 60,
   120 and 180 m. All three receive a radio frame. Which should
   have orange arrows from the origin?

   **Measure from the center.** The last two cars are 30 m away,
   inside the 38 m radius. The first is 90 m away. It can forward
   the packet towards the circle while staying outside it.
   :ned:`ItsPacketExchangeCanvasVisualizer` draws arrows for the two
   accepting services. Use the MAC captures to see the relay hop.

.. _ug:sec:itsg5:sumo:

Coupling ITS-G5 with Eclipse SUMO and Cooperative Driving Applications
----------------------------------------------------------------------

In the :doc:`junction study </showcases/wireless/itsg5/doc/road-studies>`,
:ned:`SumoNodeManager` creates hosts with :ned:`SumoMobility`.
:ned:`SumoIntersectionStateProvider` reads traffic-light state and
:ned:`IntersectionObservationApp` interprets received map and phase
messages. Separately, :ned:`CorridorPriorityApp` uses CAMs from a
designated emergency vehicle to request phase changes.

.. _ug:sec:itsg5:next:

Measure a response
------------------

If two copies arrive, did a relay forward the packet or did the source
send another warning? :doc:`Trace the identifiers </developers-guide/ch-its-g5>`
before evaluating :doc:`a repetition policy </research-guide/ch-contention>`.

The radio can tell us that a warning reached the rear car. We
learned in :doc:`ch-sumo` when a speed request can first affect
traffic. One question remains. Would the rear car have slowed down
anyway? In :doc:`ch-cooperative-driving` we will run the same road
with the application response switched off.
