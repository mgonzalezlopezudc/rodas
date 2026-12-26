When does the car brake?
========================

1. A rider without a radio
--------------------------

At the :doc:`Salzburg crossing </showcases/wireless/itsg5/salzburg/doc/index>`
a roadside sensor sees a rider. Its Collective Perception Message (CPM)
reports an object's centre, size and heading. The car reconstructs the
front of the bicycle and predicts whether their paths will coincide.
It makes the braking decision locally.

Open the :download:`roadside capture <media/roadside.pcapng>`. Frame 4
finishes at 1.100248 s. Of its 149 bytes, 67 are the CPM payload.
Compare this with the ``Cpm`` run. The report left the application at
1.100000 s and the brake acted at 1.102146 s. The packet recorder sees
the radio frame finish. Only the actuator trace shows when the car acted.

.. list-table:: Distance of the car front upstream of the crossing
   :header-rows: 1

   * - Information available to the car
     - Rider arrives (2.65 s)
     - Rider clears (2.95 s)
   * - No warning
     - 1.076 m
     - −0.343 m
   * - Rider sends a direct report
     - 6.513 m
     - 6.513 m
   * - Roadside unit reports objects
     - 5.804 m
     - 5.804 m
   * - Roadside unit predicts the conflict
     - 6.750 m
     - 6.750 m

A negative distance means the car has passed the crossing. The last two
rows use the same sensor inputs but different predictors. Their difference
cannot be attributed solely to transmission delay.

For a closer comparison, run phase 1 and inspect ``CpmAtLimit-0`` and
``CpmOverLimit-0``. At 1.35 s both cars have a report. A measurement aged
250 ms passes the configured age check. One aged 251 ms produces a
``staleReport`` event and no brake command. A repeated measurement cannot
advance the track clock. The receiver tracks each sender and object ID
separately.

2. A damaged command inside the car
------------------------------------

Phase 2 uses a separate :doc:`vehicle platform </users-guide/ch-automotive-platform>`
with successive warning updates. The gateway moves each protected command
from CAN FD to FlexRay. Search ``Fault-0/run.log`` for ``serial=4``.
Read byte offsets from zero.

.. code-block:: text

   CAN FD in     61 bc 03 04 00 00 00 7d 03 e8 2d 00
   FlexRay out   61 bc 03 04 00 00 00 7d 03 e8 2c 00
                                               ^^

The gateway changed one bit in byte 10 after the source computed the
end-to-end checksum. A valid FlexRay frame can therefore carry the
wrong brake command. At 127.146075 ms the three cases diverge.

* ``Protected`` carries the intact command and applies 4.5 m/s².
* ``Fault`` run 0 reports a checksum error and withholds serial 4.
* ``Bypass`` receives the same damaged bytes and applies 4.4 m/s².

The receiver can remain in its valid state after one bad sample and
still reject that sample. Follow serial 8 to see a fresh command accepted
again. The two-sample recovery rule belongs to this RODAS experiment.
The checksum and counter use AUTOSAR end-to-end protection Profile 5.
