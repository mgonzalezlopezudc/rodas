Sending a 256-byte diagnostic message over CAN
==============================================

A tester needs to send a 256-byte record to an engine controller.
Even a 64-byte CAN FD frame cannot carry the whole record. Four such
frames would have room for exactly 256 bytes. Why does the monitor
record **six** frames?

For a rerun, use the :doc:`stock INET release build </README>` and the
:doc:`CAN lab setup </showcases/can/index>`. The counters and captures
can be collected in Cmdenv without a traffic simulation.

The ISO transport protocol (ISO-TP, ISO 15765-2) divides the record at
the tester and reassembles it at the engine controller. Some bytes in
each frame tell the receiver how to reassemble the record. The receiver
also sends frames in the opposite direction.

.. raw:: html

   <figure class="route-map" aria-label="One block of a CAN FD diagnostic transfer">
     <p>How a 256-byte record crosses the bus<small>Follow the sender of each frame in the CAN FD run.</small></p>
     <ol aria-label="Three stages of the CAN FD exchange">
       <li class="device client"><strong>1 · Tester</strong>The First Frame gives the total length and 62 bytes of data.</li>
       <li class="device ecu"><strong>2 · Engine ECU</strong>One Flow Control frame grants permission for four more frames.</li>
       <li class="device client"><strong>3–6 · Tester</strong>Four Consecutive Frames carry 63, 63, 63 and 5 bytes of data.</li>
     </ol>
     <p>Five frames carry data. The receiver’s reply brings the total to six.</p>
   </figure>

The Flow Control frame sets a **block size** of four (``BS = 4``) and
requests at least 2 ms of separation between Consecutive Frames
(``STmin``). After four, the tester needs fresh permission if it still
has bytes to send. Predict how often it must pause with eight-byte
Classical CAN frames.

See the `rodas/showcases/can/isotp
<https://github.com/mgonzalezlopezudc/rodas/tree/main/showcases/can/isotp>`__
directory for the complete setup.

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

First check ``engineEcu.app[0]``. Each run delivers one complete 256-byte
message. In Classical CAN, the First Frame carries six data bytes and
leaves 250. Subsequent frames carry at most seven each, requiring 36.
The receiver grants four at a time, so it sends nine Flow Control frames.
With CAN FD and bit rate switching (BRS), the First Frame carries 62 bytes.
The remaining 194 fit in one block of four Consecutive Frames.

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

The displayed time starts at the first **reception** at the monitor.
The 7.216 ms span therefore excludes the wait and transmission up
to that first reception. In simulation time the tester releases the
message at 2.000 ms. The monitor records the first frame at 2.329 ms
and the last at 9.545 ms. The two intervals are therefore

* 9.545 − 2.329 = **7.216 ms** between the monitor's first and last records.
* 9.545 − 2.000 = **7.545 ms** from the tester's release to the last record.

Use the engine application's own timestamp if you need the time of
reassembly. You can also measure the spacing within a block. CF #2
ends 2.331 ms after CF #1. The gap includes the required wait and the
next frame's transmission. The shorter final frame takes
less time to finish.

.. admonition:: Exercise · Count the last Classical frame

   After the First Frame carries six bytes, 250 remain. How much data is
   left for the 36th Consecutive Frame if the previous 35 carry seven each?

   **Subtract the full frames.** The first 35 carry 245 bytes, leaving five
   bytes for the final frame. The transport header and frame padding are
   separate from those five message bytes.

Run the experiment
------------------

Run both configurations and regenerate the comparison figure.

.. code-block:: bash

   cd showcases/can/isotp
   rodas --release -u Cmdenv -r 0 -c IsoTpClassicalCan
   rodas --release -u Cmdenv -r 0 -c IsoTpCanFdBrs
   python3 plot_results.py

Optionally inspect the CAN FD capture with TShark:

.. code-block:: bash

   tshark -r - < results/isotp_canfd.pcap

Download :download:`omnetpp.ini <../omnetpp.ini>`,
:download:`CanIsoTpShowcase.ned <../CanIsoTpShowcase.ned>`,
:download:`plot_results.py <../plot_results.py>`

Continue to :doc:`../../coexistence/doc/index` to put a diagnostic transfer
on the same bus as a high-priority control command.
