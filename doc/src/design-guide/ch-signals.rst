12. Representing physical signals
=================================

.. figure:: figures/landscapes/signals.webp
   :alt: Two technicians compare a sensor on a car’s front wheel with the speed
         shown on the dashboard.
   :align: center
   :width: 100%

A receiver must agree with the sender on both the bits and their meaning.
The speedometer's ``d2 04`` is a two-byte little-endian integer. Its first
byte contains the least significant bits, so the raw value is
``0x04d2 = 1234``. At 0.1 km/h per count and zero offset the indicated speed
is **123.4 km/h**. Treating the first byte as the most significant yields
``0xd204 = 53764`` or 5376.4 km/h. A valid frame can carry a wrong value
when the endpoints disagree about its layout.

The `vehicle DBC <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/signals/vehicle.dbc>`_
assigns the speed field alongside temperature and status. A DBC is a CAN
network description. Its signal definition supplies bit position, width,
byte order, signedness, scale and offset. The calculation is always
``physical = raw × scale + offset`` after interpreting signed fields.
For the sample ``d2 04 fe 09``, the signed temperature byte ``fe`` is
−2, and its −40 °C offset produces −42 °C. Status is 9.

.. code-block:: text

   byte          0       1       2         3
   contents     d2      04      fe        09
                +-- speed --+  temperature status
                low     high   signed

.. figure:: /users-guide/figures/automotive_signal_packing_and_gateway.svg
   :alt: Signals packed into bytes and copied through a gateway

   Signal definitions establish the byte layout before the gateway copies it.

Try the sample
--------------

Use a release build with stock INET. The run needs neither live traffic nor a display.
From the repository root, source ``setenv``, then run the `Vehicle configuration
<https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/signals/omnetpp.ini>`_
from ``examples/automotive/signals``.

.. code-block:: sh

   rodas --release -u Cmdenv -c Vehicle -r 0 --result-dir=/tmp/speed-base

Inspect ``received.pcap`` at the body ECU. Predict the displayed speed if
the two speed bytes are swapped, then run a second case in another directory.

.. code-block:: sh

   rodas --release -u Cmdenv -c Vehicle -r 0 --result-dir=/tmp/speed-swapped \
       '--*.powertrainEcu.app[0].payloadBytes=[4,210,254,9]'

The changed capture starts ``04 d2`` and decodes to 5376.4 km/h with the
same little-endian definition. This is a byte-order exercise, not a plausible
speed measurement. The `signal workbook <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/signals/README.md>`_
provides a codec example and a second sample. The
`changing-value exercise <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/signals/dynamic.md>`_
compares decoded values across separate CAN and LIN runs. In its first sample,
CAN encodes −42 °C as ``fe`` while LIN uses ``7e`` with a different offset.
Bytes alone cannot establish that physical values differ.

The codec accepts integer fields and linear scaling. It rejects multiplexed
signals and overlapping fields. Declared units and physical limits are not
enforced. Next, specify who publishes a value and when it can be transmitted
in :doc:`ch-descriptions`.
