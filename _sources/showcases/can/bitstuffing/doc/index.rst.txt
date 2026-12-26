Why equally long CAN payloads can take different times
======================================================

Replace eight bytes of ``0xAA`` with eight bytes of ``0x00``. The first
Classical CAN frame now reaches the receiver 26 µs later. The same
change makes no difference to the CAN XL time in this run.

The bits of ``0xAA`` alternate. A byte of ``0x00`` gives the sender
eight zeros in a row. In the dynamically stuffed part of a frame, the
sender inserts the opposite bit after five identical bits to give the
receiver a timing edge. The receiver removes those extra bits.

``CanApp`` sets the payload with ``fillByte``. ``CanPhy`` uses the resulting
bit pattern to calculate how long ``CanBus`` stays occupied. Compare the
two ``exact`` columns first. The ``none`` and ``worst-case`` timing modes
give reference values for the same format.

See the `rodas/showcases/can/bitstuffing <https://github.com/mgonzalezlopezudc/rodas/tree/main/showcases/can/bitstuffing>`__ directory for the complete setup.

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
capture. This first frame has no earlier traffic to wait for. Later
frames can queue. Percentages use the ``none`` value in the same row.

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

   Relative bit-stuffing overhead across protocol generations (left) and
   elapsed time from first release to reception (right).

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
