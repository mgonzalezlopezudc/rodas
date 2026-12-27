Access profiles on a shared channel
===================================

A receiver can share a channel with a sender and still fail to decode
its frames. In ``Mixed`` the final receiver gets three position reports
(CAMs) and one road warning (DENM). In ``MixedNgv`` it gets neither.
The receiver uses the same older radio in both runs. Compare the format
selected by the other stations to explain the result.

To reproduce the radio timings, use the :doc:`extended INET release build
</COMPATIBILITY>` and the :doc:`ITS-G5 lab setup <index>`. This network
runs in Cmdenv without a live SUMO road.

The previous warning reached its destination through several stations.
For the following car to use it, each relevant hop must also use a format
its receiver can decode. An access profile describes the radio and
link-layer choices used on that hop. Here we compare configured profiles
while keeping the road topology fixed.

Profile 1 uses legacy 10 MHz OFDM. Profile 2 also supports
next-generation vehicular (NGV) frames. At a profile 2 station,
``ItsG5Llc`` selects how the frame identifies its enclosed protocol,
and ``ItsG5RateSelection`` selects the radio mode. The compatibility
setting ``legacyGeoNetworking`` combines the older LLC/SNAP header
with ``NON_NGV_10``. Native NGV identifies the protocol directly by
EtherType using EtherType Protocol Discrimination (EPD). Forwarded
packets use the chosen format too.

.. figure:: figures/road-topology.png
   :align: center
   :alt: The Qtenv road topology with the final receiver on the right.

   In ``Mixed`` and ``MixedNgv``, the rightmost station stays on profile 1
   while the other stations operate on profile 2.

.. code-block:: sh

   for config in Profile1 Profile2 Mixed MixedNgv; do
       rodas --release -u Cmdenv -c "$config" -r 0
   done

Before reading the counts, predict which mixed configuration lets the
profile 1 receiver decode the other stations’ frames. The table records
application deliveries at that ``receiver`` during four-second runs at
seed set 0. It also identifies the sender-side format.

.. figure:: media/profile-delivery.png
   :align: center
   :alt: The receiver decodes three CAMs and accepts one DENM action in Profile1, Profile2, and Mixed. Both counts are zero in MixedNgv.

   The receiver's application-layer counters show the effect of the
   profile 2 transmission format in the two mixed runs.

.. list-table::
   :header-rows: 1

   * - Configuration
     - Profile at roadside, relay, vehicle
     - Profile at receiver
     - Format used at vehicle
     - CAMs received
     - DENMs accepted
   * - ``Profile1``
     - 1
     - 1
     - Legacy OFDM with LLC/SNAP
     - 3
     - 1
   * - ``Profile2``
     - 2
     - 2
     - NGV with EtherType Protocol Discrimination (EPD)
     - 3
     - 1
   * - ``Mixed``
     - 2
     - 1
     - ``NON_NGV_10`` with LLC/SNAP
     - 3
     - 1
   * - ``MixedNgv``
     - 2
     - 1
     - NGV with EPD
     - 0
     - 0

.. admonition:: Exercise · A mixed radio fleet

   Which mixed configuration lets the profile 1 receiver decode the
   other stations, and what does it receive?

   In ``Mixed``, the compatibility format lets it receive **three CAMs
   and one warning**, matching the two uniform networks. It receives
   neither service in ``MixedNgv``, where the others use native NGV.
   This result applies to the devices and formats configured here.

Verify the counts below. The ``datarateSelected:vector`` under
``vehicle.wlan.mac.hcf`` shows selected rates of 6 Mb/s for legacy and
``NON_NGV_10``, and 6.5 Mb/s for native NGV.

.. code-block:: sh

   opp_scavetool query -l -T s \
       -f 'module =~ "**.receiver.*" AND (name =~ "camReceived:count" OR name =~ "denmReceived:count")' \
       results/Profile1-*.sca results/Profile2-*.sca results/Mixed-*.sca results/MixedNgv-*.sca

``Profile1`` also writes an IEEE 802.11 MAC capture of the vehicle's
transmissions. The CAMs have a broadcast destination, GeoNetworking
EtherType ``0x8947``, single-hop header type ``0x50``, BTP-B next-header
value 2, and destination port 2001.

.. code-block:: sh

   tshark -n -r results/profile1-cam.pcapng \
       -Y 'llc.type == 0x8947 && btpb.dstport == 2001' \
       -T fields -e frame.number -e wlan.da -e llc.type \
       -e geonw.ch.htype -e geonw.ch.nh -e btpb.dstport

Even compatible radios share a finite channel. Continue to
:doc:`congestion` to examine what happens when the source offers packets
faster than the interface can send them.
