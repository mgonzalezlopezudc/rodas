Geographic delivery of a road warning
=====================================

Four packets pass through the relay, yet its warning count stays at
zero. Each of the two cars farther down the road accepts one warning.
Follow the first packet across three radio hops and then identify the
event described by all four packets. The route and event identity
explain the two counts.

To reproduce the radio timings, use the :doc:`extended INET release build
</COMPATIBILITY>` and the :doc:`ITS-G5 lab setup <index>`. This network
runs in Cmdenv without a live SUMO road.

A following car may need to learn about a hazard beyond the sender’s
direct radio reach. A Decentralized Environmental Notification Message
(DENM) describes an event, while GeoBroadcast addresses a geographic
area. Stations along the route may
forward a copy before it reaches that area.

At 750 ms a roadside station issues a DENM about a stationary vehicle.
CAM generation is disabled for this run. The GeoBroadcast destination is a circle with a
38 m radius centered near x = 150 m. Adjacent stations are in radio range
and the intended receiver is three hops from the roadside station.

.. figure:: figures/road-topology.png
   :align: center
   :alt: Qtenv canvas showing four stations spaced 60 meters apart along the road.

   The stations in Qtenv sit at x = 0, 60, 120, and 180 m. The two
   rightmost stations are inside the destination circle.

.. figure:: forwarding.svg
   :alt: The roadside unit sends to the relay, which sends to the vehicle. Only the vehicle and final receiver deliver the warning to their services.

   The arrows along the road are transmissions. The downward arrows
   show delivery to a local service.

``DenmEventSource`` supplies hazard information to ``DenmService``,
which submits the warning through ``Btp``. The router uses positions
learned from GeoNetworking beacons to choose a next hop. The ``relay``
forwards the packet toward the destination area. Inside the area,
``vehicle`` delivers it to its own service and broadcasts it toward
``receiver``. BTP-B port 2002 selects ``DenmService`` for local delivery.

.. admonition:: Exercise · Forwarding and acceptance

   Suppose you had only the two receiving cars' service logs. Could
   you tell whether the roadside station reached them directly?

   **Look for the transmitting neighbor.** Both logs identify the
   same original event. To reconstruct the route, match its first
   network packet across the three MAC captures below. The relay
   can forward it even though its own service accepts no warning.

The diagram stops at the third hop, where the second vehicle receives
the packet. That vehicle's router also forwards the packet. Its outgoing
copy is outside the three captures below.

.. code-block:: sh

   rodas --release -u Cmdenv -c DenmGeoBroadcast -r 0
   for station in roadside relay vehicle; do
       printf '%s\n' "$station"
       tshark -n -r "results/denm-$station.pcapng" \
           -Y 'btpb.dstport == 2002 && geonw.seq_num == 0' \
           -T fields -e frame.time_epoch -e wlan.da \
           -e geonw.ch.htype -e geonw.bh.rhl -e btpb.dstport
   done

At seed set 0, all three captures show the first GeoBroadcast sequence
and circular header type (``0x40``). The remaining hop limit falls from
10 at the roadside station to 9 at the relay and 8 at the vehicle. The
first two MAC destinations name individual stations. The third uses the
broadcast address ``ff:ff:ff:ff:ff:ff``. Departures at 750.248, 750.663
and 751.078 ms are 415 µs apart. These are transmission times, so use
the service results to establish when an application accepted the message.

.. figure:: media/denm-forwarding.png
   :align: center
   :alt: The first DENM appears in roadside and relay unicast captures, then in the in-area vehicle broadcast capture.

   Transmission times from the three MAC captures, relative to the
   first recorded frame. The marker shape identifies the MAC destination
   mode and the labels show the GeoNetworking remaining hop limit.

Why four packets produce one warning
------------------------------------

The roadside application submits **one event**, called an action, four
times at 250 ms intervals. Remove ``&& geonw.seq_num == 0`` from the
filter to inspect every submission. Each receives a new GeoNetworking
sequence number, from 0 to 3, and each takes the same route. The
roadside station and relay use unicast. The first vehicle inside the
area broadcasts.

A forwarded packet advertises the original sender’s position. Neighbors
learn the relay’s own position from its beacons, which continue on their
own timer.
In the relay capture, look for ``geonw.ch.htype == 0x10``. A beacon
at 775.807 ms follows the first forwarding at 750.663 ms. Forwarding
leaves the relay's beacon timer running.

Repeated transmissions give receivers additional opportunities to learn
about the same event. They are separate network submissions, so the
sequence number changes, but the service can recognize the repeated action.
This distinction prevents a packet count from being mistaken for a count
of independent hazards.

The two in-area stations each accept the action once and expire it
at 2.75 s. The relay forwards all four packets and records zero
accepted warnings. Compare ``denmSubmitted`` at the roadside unit with
``denmReceived`` and ``denmExpired`` at each of the other stations.

.. code-block:: sh

   opp_scavetool query -l -T s \
       -f 'module =~ "**.denm" AND name =~ "denm*:count"' \
       results/DenmGeoBroadcast-*.sca

To decide whether a later copy belongs to the same :term:`action`,
:doc:`compare the service and forwarding traces </developers-guide/ch-its-g5>`.

The next lesson, :doc:`profiles`, asks whether every radio on the path
can decode the format used for these position reports and warnings.
