Sending a 256-byte diagnostic message over CAN
==============================================

The engine application receives one 256-byte diagnostic message in each
run. Open the two captures and you’ll find 46 frames in one and just six
in the other.

A Classical CAN frame holds at most eight bytes. The ISO transport
protocol (ISO-TP, ISO 15765-2) splits the message at the tester and
reassembles it at the engine. Some of the frames on the wire carry
permission to send more data.

Start with the CAN FD run. The First Frame announces the message length.
The receiver answers with a Flow Control frame authorizing up to four
Consecutive Frames per block (``BS = 4``) and requesting a minimum separation
of 2 ms (``STmin``). Count how many blocks each frame format needs.

See the `rodas/showcases/can/isotp <https://github.com/mgonzalezlopezudc/rodas/tree/main/showcases/can/isotp>`__ directory for the complete setup.

How the nodes interact
----------------------

Three nodes share a ``CanBus``. At 2 ms the tester (``diagTester``) hands
one 256-byte message to ``IsoTp``. The tester sends the data on identifier
``0x7E0``. The engine controller (``engineEcu``) sends its Flow Control
replies on ``0x7E8``. At both ends ``CanApp`` uses ``useIsoTp = true``.

The third node (``busSniffer``) records the exchange in a SocketCAN
packet capture. Use that file to count the individual frames and the
engine's application counter to check reassembly.

.. figure:: media/topology.png
   :align: center
   :width: 80%
   :alt: A tester and engine controller exchange frames while a third node records traffic.

   Network topology of ``CanIsoTpShowcase`` in Qtenv.

Compare the two configurations in :download:`omnetpp.ini <../omnetpp.ini>`.
The parameter ``txDl`` limits each frame's CAN payload, including
the transport protocol's control bytes.

- ``IsoTpClassicalCan`` allows eight bytes per frame
  (``frameFormat = "cbff"``). Open ``results/isotp_classical.pcap``.
- ``IsoTpCanFdBrs`` allows 64 bytes and switches to a higher bit rate
  for the data (``frameFormat = "fbff"``, ``brs = true``).
  Open ``results/isotp_canfd.pcap``.

Results
-------

Check ``engineEcu.app[0]`` first. Both runs deliver one 256-byte message.
In the Classical run the first frame carries six data bytes, leaving 250.
At seven data bytes per subsequent frame, the sender needs 36 more
frames. The receiver grants permission for four at a time, so it
replies nine times. With CAN FD and bit rate switching (BRS), the
first frame carries 62 bytes. The remaining 194 bytes fit in a single
block of four frames.

.. list-table:: 256-byte ISO-TP transfer comparison (BS = 4, STmin = 2 ms)
   :header-rows: 1

   * - Metric
     - Classical CAN (``txDl = 8 B``)
     - CAN FD + BRS (``txDl = 64 B``)
     - Classical / FD
   * - First Frame (FF)
     - 1 (6 payload bytes)
     - 1 (62 payload bytes)
     - 1
   * - Consecutive Frames (CF)
     - 36 (7 B × 35 + 5 B × 1)
     - 4 (63 B × 3 + 5 B × 1)
     - 9
   * - Flow Control (FC) frames
     - 9 (1 per block of 4 CFs)
     - 1 (all 4 CFs fit in 1 block)
     - 9
   * - Total CAN frames on wire
     - 46
     - 6
     - 7.7
   * - First to last capture timestamp
     - 78.272 ms
     - 7.216 ms
     - 10.8

.. figure:: media/isotp_comparison.png
   :align: center
   :width: 95%
   :alt: The 256-byte transfer spans 78.272 ms on Classical CAN and 7.216 ms on CAN FD in the captures.

   Count four data frames after each Flow Control reply. In the lower
   trace the whole transfer fits in one such block.

The `introductory CAN example <https://github.com/mgonzalezlopezudc/rodas/tree/main/examples/can>`_
uses the same block size with a 512-byte message. Its CAN FD capture
spans 16.556 ms because it needs eight Consecutive Frames and two Flow
Control replies. Compare the two captures at the end of the first block.

Read the SocketCAN capture
~~~~~~~~~~~~~~~~~~~~~~~~~~

``CanNode`` uses the SocketCAN capture format (link type 227).
Open ``results/isotp_canfd.pcap`` in TShark and follow the two IDs.
The tester sends on ``0x7E0`` and the engine controller replies on
``0x7E8``. The times below are relative to the first recorded frame.

.. code-block:: text

   1   0.000000  →  CANFD 72 ID: 2016 (0x7e0), Length: 64   # FF (62 B data)
   2   0.000112  →  CANFD 72 ID: 2024 (0x7e8), Length: 8    # FC (CTS, BS=4, STmin=2ms)
   3   0.000449  →  CANFD 72 ID: 2016 (0x7e0), Length: 64   # CF #1 (63 B data)
   4   0.002780  →  CANFD 72 ID: 2016 (0x7e0), Length: 64   # CF #2 (63 B data)
   5   0.005111  →  CANFD 72 ID: 2016 (0x7e0), Length: 64   # CF #3 (63 B data)
   6   0.007216  →  CANFD 72 ID: 2016 (0x7e0), Length: 8    # CF #4 (5 B data, padded to 8 B)

The capture clock starts at the end of the First Frame. The final
timestamp therefore excludes that frame's own transmission time. For
example, CF #2 ends 2.331 ms after CF #1. The gap includes the required
wait and the next frame's transmission. The shorter final frame takes
less time to finish.

Run the experiment
------------------

Run both configurations, inspect the CAN FD capture with ``tshark``
and regenerate the comparison figure.

.. code-block:: bash

   cd showcases/can/isotp
   rodas --release -u Cmdenv -r 0 -c IsoTpClassicalCan
   rodas --release -u Cmdenv -r 0 -c IsoTpCanFdBrs
   tshark -r - < results/isotp_canfd.pcap
   python3 plot_results.py

Download :download:`omnetpp.ini <../omnetpp.ini>`,
:download:`CanIsoTpShowcase.ned <../CanIsoTpShowcase.ned>`,
:download:`plot_results.py <../plot_results.py>`
