Which CAN frames reach each application?
========================================

A shared vehicle bus can carry radar, powertrain and entertainment data
at the same time. Each receiving controller needs only part of that traffic.
Here the radar interface sees 190 frames, while its application receives
50. Follow the frames through the acceptance filter to explain the two
counts and compare them with the other receivers.

For a rerun, use the :doc:`stock INET release build </README>` and the
:doc:`CAN lab setup </showcases/can/index>`. The counters and captures
can be collected in Cmdenv without a traffic simulation.

``CanMac`` counts incoming frames before applying ``CanAcceptanceFilter``.
For CAN XL, the filter can inspect a virtual channel identifier (VCID)
and an acceptance field (AF) as well as the frame identifier. For example,
the radar rule below ignores the identifier, requires VCID ``0x10`` and
checks only the top byte of AF for ``0xA1``. A mask bit of one means
“compare this bit”.

See the `rodas/showcases/can/filtering
<https://github.com/mgonzalezlopezudc/rodas/tree/main/showcases/can/filtering>`__
directory for the complete setup.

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

Begin with ``UnfilteredComparison``. Each receiving application gets all
190 frames, or 117,920 B of payload. In ``VirtualChannelFiltering``, the
radar controller's MAC still counts all 190, but its application accepts
50 radar frames. The 200 ms observation window contains 50 releases at
the configured 4 ms interval. The receiver-side rule selects delivered
frames after they have occupied the shared bus.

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

For ``legacyEcu``, filtering removes **89.5%** of frames and **99.86%** of
payload bytes before application delivery, reducing the latter from 117,920
B to 160 B. The bus still carries all 190 frames. These are deliberate
selection decisions at the receiver, so they do not establish that the
network lost those frames.

.. figure:: media/filtering_isolation.png
   :align: center
   :width: 95%
   :alt: Each controller sees 190 frames. The radar application accepts 50, powertrain 40, entertainment 80 and chassis 20.

   Compare accepted and filtered counts in the left panel, then compare
   payload volumes on the right. The frame and byte fractions differ because
   the four streams have different payload sizes.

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

.. admonition:: Exercise · Decode a mask

   The radar filter checks AF with ``0xA1000000/0xFF000000``. Would an
   AF of ``0xA100002A`` satisfy that portion of the rule?

   **Compare the masked bits.** Both values have ``0xA1`` in the top byte,
   and the other bytes have zero mask bits, so the AF portion matches.
   The frame must also satisfy the rule's VCID condition.

Run the experiment
------------------

.. code-block:: bash

   cd showcases/can/filtering
   rodas --release -u Cmdenv -r 0 -c VirtualChannelFiltering
   rodas --release -u Cmdenv -r 0 -c UnfilteredComparison
   python3 plot_results.py

Optionally inspect the first six captured frames with TShark:

.. code-block:: bash

   tshark -r - -c 6 < results/canxl_backbone.pcap

Download :download:`omnetpp.ini <../omnetpp.ini>`,
:download:`CanFilteringShowcase.ned <../CanFilteringShowcase.ned>`,
:download:`plot_results.py <../plot_results.py>`

Where does the extra traffic disappear? Follow the
:doc:`receiving controller </developers-guide/ch-can>` and compare
:doc:`the two-frame acceptance test </verification-guide/ch-correctness>`.
That test uses an identifier mask in a separate network.

The next lesson, :doc:`../../bitstuffing/doc/index`, returns to the wire
to examine how a frame's data pattern affects its transmission time.
