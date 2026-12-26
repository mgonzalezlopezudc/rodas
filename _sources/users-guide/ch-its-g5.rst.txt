.. _ug:cha:its-g5:

ETSI ITS-G5 vehicular networking
================================

.. figure:: figures/landscapes/its-g5.webp
   :alt: A roadside unit broadcasts a lane closure warning to cars approaching a
         maintenance truck on a coastal motorway.
   :align: center
   :width: 100%

A car receives a warning about a blocked lane. Its router forwards the packet,
but the car's own warning service never sees it. The car is outside the area
the warning addresses. The next car is inside it.

The same radio also carries routine speed reports. Those usually go just
one hop. To follow either message, separate the decision to relay a
packet from the decision to deliver it locally.

ITS-G5 is a direct wireless system for intelligent transport systems.
In RODAS, vehicles and roadside units (RSUs) share a 5.9 GHz channel.
They use **facilities services**, the software that creates and
interprets position reports, warnings and intersection information.
The modeled messages are unsigned.

.. important::

   Stock INET 4.8.0 supports a limited profile 1. Use the
   :doc:`extended build </COMPATIBILITY>` for native access without
   association, full airtime admission and profile 2. The radio
   comparisons below assume that build.

.. _ug:sec:itsg5:theory:

What changes when stations move?
--------------------------------

Vehicles can pass through radio range before a conventional Wi-Fi
connection would be useful. In **outside the context of a basic service
set** (OCB) operation, stations on the same channel exchange frames
without first joining an access point.

Profile 1 uses IEEE 802.11p. With a 10 MHz channel the OFDM symbol
lasts 8 µs, including a 1.6 µs guard interval. The longer guard interval
accommodates echoes arriving later. Motion raises a separate problem.
At a radial speed of 30 m/s and 5.9 GHz, the Doppler shift is about
590 Hz. A channel estimate made at the start of a long frame can become
less useful by its end. Profile 2 adds IEEE 802.11bd next-generation
vehicular (NGV) formats with training symbols inside the frame
(**midambles**). This explains the format. A packet-level run does
not measure the accuracy of a channel estimator.

.. figure:: figures/itsg5_ofdm_doppler_and_cam.png
   :align: center
   :width: 100%
   :alt: The radio uses longer symbols on a narrower channel. Motion changes the position a vehicle reports.

   Compare the symbol durations and then follow the moving vehicle.
   Radio timing and the application's reporting interval are separate.

How often should a vehicle speak?
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A **Cooperative Awareness Message (CAM)** carries position, heading and
speed. In :doc:`the moving vehicle example </showcases/wireless/itsg5/doc/cam>`,
the car moves 15 m each second. With checks every 100 ms it travels
4.5 m in three checks, exceeding the 4 m motion threshold. A stationary
car can wait about a second between reports.

When many stations send frequent reports, channel access takes longer
and queued reports can become stale. **Decentralized congestion control
(DCC)** lets each station limit its own transmissions. The **channel
busy ratio (CBR)** measures the fraction of an observation interval
that the channel appears busy. Different stations may see different
ratios.

.. figure:: figures/itsg5_dcc_mechanism.png
   :align: center
   :width: 100%
   :alt: Channel congestion can delay queued frames and can also slow the generation of new reports.

   Read the two effects separately. The access layer can hold a queued
   packet. With feedback enabled, the application can also postpone
   creating the next report.

Who should receive a warning?
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A **Decentralized Environmental Notification Message (DENM)** describes
an event with a location and lifetime. Unlike an individual position
report, a warning can be repeated or cancelled. The originating station
and event sequence number identify the action. Each transmission of the
same action can have a new network sequence number.

**GeoNetworking** addresses an area. In single-hop broadcast (SHB) a
station sends a message to its immediate neighbors. In geographic
broadcast (GeoBroadcast or GBC) the destination is a region such as a
circle or rectangle.

* Outside the region, a relay can send to a neighbor that makes progress
  toward it. Beacons provide position information for this choice.
* Inside the region, a receiver can deliver the warning to its local
  service and broadcast it to other stations. Duplicate checks and the
  remaining hop limit constrain forwarding.

.. figure:: figures/itsg5_geobroadcast_forwarding.png
   :align: center
   :width: 100%
   :alt: A relay outside the destination area sends a warning toward the area. A station inside can broadcast it locally.

   Follow the warning toward the destination, then across it. The
   :doc:`three-hop example </showcases/wireless/itsg5/doc/denm>` shows
   how a relay outside the region forwards without local acceptance.

The **Basic Transport Protocol (BTP)** uses ports to deliver messages
to services. At a junction, a **MAPEM** supplies lane geometry and
the mapping from a vehicle's path through the junction to a signal group.
A **SPATEM** supplies the current signal phase and timing. A vehicle
needs both pieces to tell which light governs its turn.

.. _ug:sec:itsg5:overview:

ETSI ITS-G5 Modeling in RODAS
-----------------------------

Open ``ItsG5Road.ned`` in ``showcases/wireless/itsg5``. Vehicles and
roadside units use :ned:`ItsStation`. They share a radio medium and
a coordinate system that maps positions in metres to geographic
coordinates. Trace a service message down to the radio and back up
at a receiving station.

.. figure:: figures/itsg5_stack.png
   :align: center
   :width: 100%
   :alt: Messages move from services through BTP and GeoNetworking to the radio. Channel measurements travel back to the sender.

   Follow a message down through its BTP-B port to the radio. Follow
   the busy-ratio measurements back to the sender to see where
   congestion control can change the next transmission.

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

.. figure:: figures/itsg5_edca_and_v2x_channels.svg
   :align: center
   :width: 100%
   :alt: Vehicular channels have different center frequencies. Traffic classes contend for access using different parameters.

   The channel index selects a frequency. Enhanced distributed channel
   access (EDCA) assigns contention parameters to traffic queues.
   A higher priority increases the chance of early access. Busy time,
   backoff and collisions still affect the result.

.. note::

   For Profile 1 channel busy ratio measurement (:ned:`ItsG5LocalBusyRatio`),
   configure :ned:`Ieee80211ScalarRadioMedium` with arrival filters disabled
   (``rangeFilter = ""``, ``listeningFilter = false``,
   ``macAddressFilter = false``, ``radioModeFilter = false``) so signals above
   −85 dBm are observed even during local transmission.

.. _ug:sec:itsg5:dcc:

Configuring Decentralized Congestion Control (DCC)
--------------------------------------------------

A busy channel can delay a report at two points. The interface can hold
a packet that's already waiting, and the application can postpone
creating the next one. In the extended build, check how each uses the
channel busy ratio (CBR).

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

In ``DenmGeoBroadcast`` the orange arrows from
:ned:`ItsPacketExchangeCanvasVisualizer` connect the origin to accepting
services. To inspect each radio hop, use the MAC captures. The two
views answer different questions.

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

:doc:`ch-sumo` explains when a request can first change the traffic.
:doc:`ch-cooperative-driving` compares a response with controls that
leave the traffic model in charge.
