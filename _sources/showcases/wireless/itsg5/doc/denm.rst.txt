Geographic delivery of a road warning
=====================================

The relay forwards four packets and accepts zero warnings. Each of the
two cars farther down the road accepts one warning. To reconcile the
counts, follow the first packet across three radio hops, then check
which event the next three packets describe.

At 750 ms a roadside station issues a Decentralized Environmental
Notification Message (DENM) about a stationary vehicle. CAM generation
is disabled for this run. The GeoBroadcast destination is a circle with a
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

``DenmEventSource`` supplies the hazard information to ``DenmService``.
The service submits the warning through ``Btp``. The router chooses a
next hop using positions learned from GeoNetworking beacons. The ``relay``
forwards it toward the area. The ``vehicle`` delivers it to its own service
and broadcasts it to reach the ``receiver``. BTP-B port 2002 selects
``DenmService`` inside the destination circle.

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

At seed set 0 the three captures show the same first GeoBroadcast
sequence and circular header type (``0x40``). The remaining hop limit
goes from 10 at the roadside station to 9 at the relay and 8 at the
vehicle. The first two MAC destinations identify individual stations.
The last is the broadcast address ``ff:ff:ff:ff:ff:ff``. The three
departures occur at 750.248, 750.663 and 751.078 ms. The two gaps
are each 415 µs. A departure time alone cannot establish when an
application accepted the message.

.. figure:: media/denm-forwarding.png
   :align: center
   :alt: The first DENM appears in roadside and relay unicast captures, then in the in-area vehicle broadcast capture.

   Transmission times from the three MAC captures, relative to the
   first recorded frame. The marker shape identifies the MAC destination
   mode and the labels show the GeoNetworking remaining hop limit.

Why four packets produce one warning
------------------------------------

The roadside application submits **one event** (called an action)
four times at 250 ms intervals. Remove ``&& geonw.seq_num == 0`` from
the filter to see all four. Each submission gets a new GeoNetworking
sequence number, from 0 to 3. All four take the same route. The
roadside station and the relay each use unicast. The first vehicle
inside the area broadcasts.

A forwarded packet advertises the original sender's position. The
relay still needs its own beacons to tell neighbors where it is.
In the relay capture, look for ``geonw.ch.htype == 0x10``. A beacon
at 775.807 ms follows the first forwarding at 750.663 ms. Forwarding
leaves the relay's beacon timer running.

The two in-area stations each accept the action once and expire it
at 2.75 s. The relay forwards all four packets and records zero
accepted warnings. Compare ``denmSubmitted`` at the roadside unit with
``denmReceived`` and ``denmExpired`` at each of the other stations.

.. code-block:: sh

   opp_scavetool query -l -T s \
       -f 'module =~ "**.denm" AND name =~ "denm*:count"' \
       results/DenmGeoBroadcast-*.sca
