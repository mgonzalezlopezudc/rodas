When does the car brake?
========================

A car is turning across a cyclist's path. The rider carries no
radio. Who can tell the car about the bicycle, and who should decide
whether to brake?

Use the supplied captures on paper or repeat phases 1 and 2 with
:doc:`extended INET </COMPATIBILITY>` in release mode and SUMO.
The :doc:`lab setup <index>` explains how to select a phase.

We will follow two experiments. The first changes what the car learns
about the crossing. The second begins with a command already inside a
car and changes one bit on its way to the actuator.

1. A rider without a radio
--------------------------

At the :doc:`Salzburg crossing </showcases/wireless/itsg5/salzburg/doc/index>`,
a roadside sensor detects the rider. It can send a warning after
predicting a conflict itself, or share its observations and let the
car decide. That second approach is **collective perception**.
A Collective Perception Message (CPM) reports the object's center,
size and heading. The car uses those measurements to locate the
front of the bicycle and predict whether the two paths coincide.

Open the :download:`roadside capture <media/roadside.pcapng>` at
frame 4. Of its 149 bytes, 67 are the CPM payload. In ``Cpm`` the
application released the message at 1.100000 s. The recorder shows
the frame finishing at 1.100248 s. Follow the command into the
car and you will find the brake acting at 1.102146 s. The radio
accounts for just 248 µs of the 2.146 ms interval.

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

Read across the first row. When the rider enters, the car's front
is 1.076 m short of the crossing. By the time the rider clears it,
the car's front is 0.343 m beyond it. In the last two rows the
sensor input is the same, but the car and roadside unit use different
predictors. Their stopping positions cannot isolate the effect of
radio delay.

A measurement ages as the rider moves. To see the effect of one
extra millisecond, run phase 1 and inspect ``CpmAtLimit-0`` and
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

.. admonition:: Exercise · Decode the changed byte

   At byte offset 10, the original demand is ``0x2d``. The outgoing
   value is ``0x2c``. One count represents 0.1 m/s². How would a
   receiver that trusted the new value brake?

   **Convert to decimal.** The demand has fallen from 45 to 44
   counts, or from 4.5 to 4.4 m/s². The gateway changed the bit
   after the source computed its end-to-end checksum. A valid
   FlexRay frame can carry the altered value because the change
   occurred before that frame was transmitted.

Compare the three receiver decisions at 127.146075 ms.

* ``Protected`` carries the intact command and applies 4.5 m/s².
* ``Fault`` run 0 reports a checksum error and withholds serial 4.
* ``Bypass`` receives the same damaged bytes and applies 4.4 m/s².

The receiver can remain in its valid state after one bad sample and
still reject that sample. Follow serial 8 to see a fresh command accepted
again. The two-sample recovery rule belongs to this RODAS experiment.
The checksum and counter use AUTOSAR end-to-end protection Profile 5.

In :doc:`the next experiment <priority>`, two ambulances ask the
same controller for help. How can each recognize its own answer?
