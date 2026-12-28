The missing three bytes
=======================

A trailer goes offline with seven bytes of a ten-byte diagnostic
record on the bus. The sender already knows it failed. **How long
will the two listeners keep waiting?**

.. raw:: html
   :file: trailer.html

Choose **Off at 215 ms** and press **Disconnect**. The amber bar shows
the time left on the first listener's timer. Press **Timeout** and
then switch to **Off at 225 ms**. Look at the two delivery counts.
:download:`Save the offline replay <trailer.html>` to inspect individual
frames without RODAS.

One more packet
---------------

The lower strip shows the last complete frame seen by a passive
Controller Area Network (CAN) monitor. Read from left to right for
the time, CAN identifier and eight data bytes. The cutaway on the
trailer shows what listener 1 can assemble from those frames.

.. figure:: media/trailer-comparison.mp4
   :class: controls no-scaled-link
   :width: 100%
   :alt: Both listeners have seven bytes. Only the lower run receives the last three bytes before the source disconnects.

   Watch the three empty positions on the right. When the lower
   run fills them, both listeners in that run deliver a third record.
   :download:`Download the film <media/trailer-comparison.mp4>`.

A J1939 Broadcast Announce Message (BAM) tells both listeners to expect
ten bytes in two packets. In this broadcast the first data packet is
``01 00 FF 64 00 03 01 C8``. Drop the sequence number ``01`` and
seven bytes remain. The next packet is ``02 00 04 02 FF FF FF FF``.
Drop the sequence number and four padding bytes. Only **00 04 02**
belong in the three empty positions.

.. list-table:: What happened to the third broadcast?
   :header-rows: 1
   :class: observation-table

   * - Source disconnects
     - Last frame before disconnect
     - Outcome at both listeners
   * - 205 ms
     - BAM at 201.958 ms
     - Timeout at 231.958 ms
   * - 215 ms
     - Packet 1 at 212.238 ms
     - Timeout at 242.238 ms
   * - 225 ms
     - Packet 2 at 222.520 ms
     - Delivery at 222.520 ms

In the first two runs the sender's ``J1939TransportApp`` immediately
reports failure. Neither listener receives a disconnect notification.
Each waits **30 ms after its last transport frame**. In the middle run
the listener therefore waits 242.238 − 215 = **27.238 ms** after the
sender goes offline. In the last run the record is already complete.

Can the trailer finish the old record?
--------------------------------------

Choose **New address**. The trailer keeps its controller identity,
called NAME 2. A second controller challenged its initial address
``0x80``, so the trailer was using ``0x81`` before disconnecting.
After reconnection at 300 ms, the monitor sees its claim for
``0x82`` at 300.284 ms.

After a configured 100 ms settling interval, the trailer starts with
a fresh announcement and packet 1. The listeners have already discarded
any incomplete record. Choose **First fresh record** to see a full
delivery on the new address. The sender alternates two payloads, so
the first one after reconnection depends on whether the previous
broadcast finished.

Inspect the evidence
--------------------

.. figure:: media/trailer-qtenv.png
   :width: 100%
   :alt: Qtenv shows the source, both listeners, a rival claimant and the monitor. The latest accepted CAN frame is 0x18ebff81 at 212.238 ms.

   **AfterSevenBytes**, with Run Until set to 216 ms. The bus panel
   still shows the data packet from 212.238 ms. The passive monitor
   cannot show the source's local failure at 215 ms.

Compare the monitor captures for
:download:`AfterAnnouncement <media/AfterAnnouncement-reconnect.pcap>`,
:download:`AfterSevenBytes <media/AfterSevenBytes-reconnect.pcap>` and
:download:`AfterCompletion <media/AfterCompletion-reconnect.pcap>`.
Match the frames to the ``transferFailed`` and ``reassembled`` vectors
on ``target.app[0]`` and ``second.app[0]``.

The application disconnects logically. All CAN controllers remain
wired to the 500 kbit/s bus. The monitor records completed frames
and cannot establish electrical silence. The 500 ms cutoff leaves
the final broadcast unfinished.

After :doc:`building RODAS </README>`, run from the project root.
Choose any of the three configuration names above. Use ``Qtenv``
in place of ``Cmdenv`` to open the bus panel.

.. code-block:: bash

   source setenv
   cd showcases/automotive/trailer
   rodas --release -u Cmdenv -c AfterSevenBytes -r 0

:doc:`Replay another experiment or regenerate the comparisons <../../replay/index>`.
