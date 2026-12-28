12. Representing physical signals
=================================

.. figure:: figures/landscapes/signals.webp
   :alt: Two technicians compare a sensor on a car’s front wheel with the speed
         shown on the dashboard.
   :align: center
   :width: 100%

The body controller receives four bytes, ``d2 04 fe 09``. Which number
should appear on the speedometer? A capture gives you the bytes. The
`vehicle DBC <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/signals/vehicle.dbc>`_
gives you the decoding rules for CAN identifier ``0x100``. In this CAN
database, **Vehicle** is the message and **Speed**, **Temperature** and
**Status** are three signals packed into its payload.

.. container::
   :name: id1

   .. raw:: html

      <figure class="bit-chart" aria-label="Three signals in four payload bytes">
        <p>Three signals in four payload bytes</p>
        <div>Payload in byte order, starting at byte 0</div>
        <div class="bits" style="--cells: 4">
          <span class="key">D2</span><span class="key">04</span><span class="other">FE</span><span class="bit">09</span>
        </div>
        <div>Byte 3 in binary, most significant bit on the left</div>
        <div class="bits" style="--cells: 8">
          <span class="idle">0</span><span class="idle">0</span><span class="idle">0</span><span class="idle">0</span>
          <span class="bit">1</span><span class="bit">0</span><span class="bit">0</span><span class="bit">1</span>
        </div>
        <p>Bytes 0 and 1 carry speed. Byte 2 carries temperature. Only the four highlighted bits of byte 3 carry status. This message leaves the other four bits unassigned.</p>
      </figure>

Read the field width, byte order and signedness first. Then apply
``physical value = raw value × scale + offset``.

#. **Speed.** The 16-bit field is little-endian. The first byte,
   ``d2``, contributes 210. The second, ``04``, contributes 4 × 256.
   That gives 1,234 counts. With 0.1 km/h per count and zero offset,
   the speed is **123.4 km/h**. The wheel speed example in
   :doc:`Chapter 8 </users-guide/ch-automotive-platform>` used a
   different definition, with 0.05 km/h per count.
#. **Temperature.** The signed eight-bit field ``fe`` represents
   254 − 256 = −2 in two's complement. With 1 °C per count and an
   offset of −40 °C, the reading is **−42 °C**.
#. **Status.** The definition starts at bit 24 and spans four bits.
   Extract the low four bits with ``0x09 & 0x0f`` to get **9**.

**Check yourself.** Suppose the last byte were ``a9``. Would status
change? The upper four bits would change from ``0000`` to ``1010``.
The receiver would still read ``1001``, or 9.

Try the sample
--------------

Use a release build with stock INET. The run needs neither live traffic nor a display.
From the repository root, source ``setenv``, then run the `Vehicle configuration
<https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/signals/omnetpp.ini>`_
from ``examples/automotive/signals``.

.. code-block:: sh

   rodas --release -u Cmdenv -c Vehicle -r 0 --result-dir=/tmp/speed-base

Inspect the CAN payload in ``/tmp/speed-base/received.pcap`` at the
body ECU. Predict the speed you would decode if the sender exchanged
the first two bytes. Keep the receiver's definition fixed.

.. code-block:: sh

   rodas --release -u Cmdenv -c Vehicle -r 0 --result-dir=/tmp/speed-swapped \
       '--*.powertrainEcu.app[0].payloadBytes=[4,210,254,9]'

The payload in ``/tmp/speed-swapped/received.pcap`` starts with
``04 d2``. Apply the same rule again. Now 4 + 210 × 256 gives
53,764 counts, or **5,376.4 km/h**. The CAN frame can pass its integrity
check even when the sender and receiver disagree about byte order.

The `signal workbook <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/signals/README.md>`_
provides a codec example and a second sample. The
`changing-value exercise <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/signals/dynamic.md>`_
compares decoded values across separate CAN and LIN runs. In its first sample,
CAN encodes −42 °C as ``fe``. LIN represents the same temperature as
``7e``, an unsigned 126 with offset −168 °C. Both receivers therefore
report −42 °C. A gateway comparing the raw bytes would miss that match.

The codec accepts integer fields and linear scaling. It rejects multiplexed
signals and overlapping fields. Declared units and physical limits are not
enforced. Next, specify who publishes a value and when it can be transmitted
in :doc:`ch-descriptions`.
