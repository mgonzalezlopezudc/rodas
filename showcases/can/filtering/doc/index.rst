Which CAN frames reach each application?
========================================

The radar controller receives 190 frames. Its application sees 50. The
entertainment system, on the same cable, gets 80. To account for the
difference, inspect each controller just before and just after it
filters incoming traffic.

``CanMac`` counts incoming frames before applying ``CanAcceptanceFilter``.
For CAN XL, the filter can inspect a virtual channel identifier (VCID)
and an acceptance field (AF) as well as the frame identifier. For example,
the radar rule below ignores the identifier, requires VCID ``0x10`` and
checks only the top byte of AF for ``0xA1``. A mask bit of one means
“compare this bit”.

See the `rodas/showcases/can/filtering <https://github.com/mgonzalezlopezudc/rodas/tree/main/showcases/can/filtering>`__ directory for the complete setup.

How the nodes interact
----------------------

The gateway (``gatewayEcu``) sends four streams on the same ``CanBus``.
Each of the four receiving electronic control units (ECUs) needs a
different stream.

.. list-table:: Traffic from the gateway in 200 ms
   :header-rows: 1

   * - Data
     - Frame selection
     - Payload
     - Period
   * - Driver assistance radar
     - XL, VCID ``0x10``, AF ``0xA1000001``
     - 512 B
     - 4 ms
   * - Powertrain
     - XL, VCID ``0x20``, AF ``0xB2000002``
     - 256 B
     - 5 ms
   * - Entertainment
     - XL, VCID ``0x30``, AF ``0xC3000003``
     - 1,024 B
     - 2.5 ms
   * - Chassis
     - Classical, ID ``0x110``
     - 8 B
     - 10 ms

In ``VirtualChannelFiltering``, each receiver has its own
``can[0].mac.acceptanceFilter``. In ``UnfilteredComparison`` all four
leave the filter empty.

.. figure:: media/topology.png
   :align: center
   :width: 85%
   :alt: One gateway sends to four controllers, each interested in a different stream.

   Network topology of ``CanFilteringShowcase`` in Qtenv.

Results
-------

In ``UnfilteredComparison`` each receiving application gets all 190
frames (117,920 B). In ``VirtualChannelFiltering`` start with the radar
controller, ``adasEcu``. Its MAC still sees 190 frames but only the
50 radar frames reach the application. Check the count by dividing
the 200 ms observation period by the radar's 4 ms send interval.

.. list-table:: Per-ECU hardware acceptance filtering results (0.2 s run)
   :header-rows: 1

   * - ECU
     - ``acceptanceFilter`` Rule
     - MAC RX
     - App RX
     - MAC Dropped
     - App Payload
   * - ``adasEcu``
     - ``0x0/0x0@0x10/0xFF:0xA1000000/0xFF000000``
     - 190
     - 50
     - 140 (73.7%)
     - 25,600 B
   * - ``powertrainEcu``
     - ``0x0/0x0@0x20/0xFF:0xB2000000/0xFF000000``
     - 190
     - 40
     - 150 (78.9%)
     - 10,240 B
   * - ``infotainmentEcu``
     - ``0x0/0x0@0x30/0xFF:0xC3000000/0xFF000000``
     - 190
     - 80
     - 110 (57.9%)
     - 81,920 B
   * - ``legacyEcu``
     - ``0x110/0x7FF``
     - 190
     - 20
     - 170 (89.5%)
     - 160 B

For ``legacyEcu``, MAC filtering removes **89.5%** of frames and **99.86%** of
payload bytes (117,920 B down to 160 B) before they reach the application.
All 190 frames still occupy the bus. The rejected frames are deliberate
filter decisions, so counting them as transmission failures would give
the wrong loss rate.

.. figure:: media/filtering_isolation.png
   :align: center
   :width: 95%
   :alt: Each controller sees 190 frames. The radar application accepts 50, powertrain 40, entertainment 80 and chassis 20.

   Per-ECU MAC-filtered vs. delivered frame counts (left) and upper-layer
   payload volume comparison (right).

Check the four streams in a capture
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Open ``results/canxl_backbone.pcap`` in Wireshark or use TShark as
shown below. The first three frames use CAN XL. Match their VCIDs and
payload lengths to the table above. The fourth uses Classical CAN, so
look for its identifier instead.

.. code-block:: text

   1   0.000000  →  CANXL 524  Priority: 256 (0x100), VCID: 16 (0x10), Length: 512
   2   0.000535  →  CANXL 1036 Priority: 768 (0x300), VCID: 48 (0x30), Length: 1024
   3   0.001520  →  CANXL 268  Priority: 512 (0x200), VCID: 32 (0x20), Length: 256
   4   0.002000  →  CAN 16     ID: 272 (0x110), Length: 8

Run the experiment
------------------

.. code-block:: bash

   cd showcases/can/filtering
   rodas --release -u Cmdenv -r 0 -c VirtualChannelFiltering
   rodas --release -u Cmdenv -r 0 -c UnfilteredComparison
   tshark -r - -c 6 < results/canxl_backbone.pcap
   python3 plot_results.py

Download :download:`omnetpp.ini <../omnetpp.ini>`,
:download:`CanFilteringShowcase.ned <../CanFilteringShowcase.ned>`,
:download:`plot_results.py <../plot_results.py>`
