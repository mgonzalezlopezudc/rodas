Why equally long CAN payloads can take different times
======================================================

The previous lesson selected frames by their fields. Here the payload
contents affect a different quantity, the time a frame occupies the bus.
Compare frames with the same payload length filled with ``0xAA`` or
``0x00``. A brake command waiting behind a frame must account for its
transmission time, including inserted bits.

For a rerun, use the :doc:`stock INET release build </README>` and the
:doc:`CAN lab setup </showcases/can/index>`. The counters and captures
can be collected in Cmdenv without a traffic simulation.

Write the two payload patterns in binary. The bits of ``0xAA`` alternate,
while ``0x00`` contributes eight zeros in a row. In the dynamically stuffed
part of a frame, the sender inserts the opposite bit after five identical
bits to give the receiver a timing edge. The receiver removes those extra
bits, but they still occupy time on the bus.

``CanApp`` sets the payload with ``fillByte``. ``CanPhy`` uses the resulting
bit pattern to calculate how long ``CanBus`` stays occupied. Compare the
two ``exact`` columns first. The ``none`` and ``worst-case`` timing modes
give reference values for the same format.

See the `rodas/showcases/can/bitstuffing
<https://github.com/mgonzalezlopezudc/rodas/tree/main/showcases/can/bitstuffing>`__
directory for the complete setup.

How the nodes interact
----------------------

In ``CanBitStuffingShowcase``, ``txEcu`` sends and ``rxEcu`` records
when it accepts each frame. Both are ``CanNode`` ECUs on a ``CanBus``.
The nominal rate is 500 kbps. CAN FD sends data at 2 Mbps and CAN XL at
10 Mbps. The twelve configurations in :download:`omnetpp.ini
<../omnetpp.ini>` try four stuffing cases for each format.

.. figure:: media/topology.png
   :align: center
   :width: 75%
   :alt: One controller sends frames with a chosen byte pattern. A second controller records reception.

   Network topology of ``CanBitStuffingShowcase`` in Qtenv.

Results
-------

Subtract the 1 ms release time from the first receive timestamp in each
capture. That first frame has no earlier traffic to wait for, while later
frames can queue. Each percentage in the table uses the ``none`` time in
the same row as its baseline. The complete encoded frame, including its
header and checksum, contributes to the measured time.

The receiver accepts a Classical CAN frame one bit before the end of
the frame. The bus then needs that last bit and a three-bit intermission
before another frame can start. At 500 kbit/s those four bits take 8 µs.
In ``ClassicalNone`` the first capture is at 1.214 ms and the second at
1.436 ms. The first interval measures **214 µs to reception**, while
successive receptions are **222 µs apart**.

.. list-table:: First release to reception and extra time due to stuffing
   :header-rows: 1

   * - Format
     - ``none``
     - ``exact`` (``0xAA``)
     - ``exact`` (``0x00``)
     - ``worst-case``
   * - Classical CAN (8 B @ 500 kbps)
     - 214 µs
     - 218 µs (+1.9%)
     - 244 µs (+14.0%)
     - 262 µs (+22.4%)
   * - CAN FD + BRS (64 B @ 500k / 2 Mbps)
     - 325 µs
     - 329 µs (+1.2%)
     - 380 µs (+16.9%)
     - 397 µs (+22.2%)
   * - CAN XL (2048 B @ 500k / 10 Mbps)
     - 1874 µs
     - 1878 µs (+0.2%)
     - 1878 µs (+0.2%)
     - 1880 µs (+0.3%)

With exact timing, switching from alternating bits to zeros adds 26 µs
for Classical CAN and 51 µs for CAN FD. Both XL captures give 1,878 µs.
XL uses fixed stuffing positions in the high-speed data phase. The
arbitration header can still contribute extra time.

.. figure:: media/bitstuffing_overhead.png
   :align: center
   :width: 95%
   :alt: Changing alternating data bits to zeros adds 26 microseconds to Classical CAN and 51 to CAN FD. Both XL payloads take the same time.

   Use the left panel to compare overhead as a percentage of each format's
   unstuffed time. The right panel shows elapsed time, so its values also
   reflect different payload sizes and data rates.

.. admonition:: Exercise · Translate time into bits

   The exact Classical CAN zero pattern takes 26 µs longer than the
   alternating pattern. How many 500 kbit/s bit times is that?

   **Divide by the bit time.** Each bit takes 2 µs, so the difference is
   13 bit times. This comparison covers the complete encoded frame,
   including any pattern-dependent changes outside the payload.

Run the experiment
------------------

.. code-block:: bash

   cd showcases/can/bitstuffing
   for c in ClassicalNone ClassicalExactAA ClassicalExact00 ClassicalWorstCase \
            CanFdNone CanFdExactAA CanFdExact00 CanFdWorstCase \
            CanXlNone CanXlExactAA CanXlExact00 CanXlWorstCase; do
       rodas --release -u Cmdenv -r 0 -c "$c"
   done
   python3 plot_results.py

Download :download:`omnetpp.ini <../omnetpp.ini>`,
:download:`CanBitStuffingShowcase.ned <../CanBitStuffingShowcase.ned>`,
:download:`plot_results.py <../plot_results.py>`

Continue to :doc:`../../rtroneshot/doc/index` to compare requested and
periodic sensor readings and to revisit lost arbitration bids.
