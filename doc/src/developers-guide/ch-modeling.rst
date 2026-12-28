.. _dg:cha:modeling:

.. _translating-a-protocol-into-a-model:

28. Translating a protocol into a model
=======================================

.. figure:: figures/landscapes/dev-modeling.webp
   :alt: A model builder places a chip in a miniature car with two wired
         controllers. Its full-size counterpart stands on the quay outside.
   :align: center
   :width: 100%

Two CAN controllers start transmitting together. At the first identifier
bit where they disagree, one stops. Does the simulator need an event for
every bit? Follow the competing frames to see which decisions require an
event and which the model can calculate in advance.

A frame across four boundaries
------------------------------

Suppose frames with base identifiers ``0x080`` and ``0x100`` become ready
on different controllers at the same time. The identifier and payload
travel with each frame. The queue remembers which packets are waiting,
the MAC tracks its current attempt and the bus keeps track of the
transmission phase. This is the model's **state**. The bit rates and
filter rules come from the configuration. A timer schedules a future
change in state. A signal lets an observer record that change.

.. list-table:: One round on an idle bus
   :header-rows: 1
   :class: observation-table

   * - Stage
     - What to look for
   * - Release
     - Each application sends a packet with a CAN request.
   * - Waiting
     - Each queue holds its packet until the MAC requests it.
   * - Arbitration
     - The MACs submit bids. The bus selects ``0x080`` over ``0x100``.
   * - Frame end
     - The bus and MACs report transmission and reception outcomes.
   * - Delivery
     - The receiving MAC emits its receive signal before filtering.

The exact times depend on the configuration and competing traffic. Follow
``canArbitrationLost`` for the losing attempt and ``packetReceivedFromLower``
for the receiver's pre-filter observation. Application delivery is a separate
observation. The bus must schedule arbitration and phase changes because other
nodes can act at those boundaries. The PHY can calculate the length of an
undisturbed frame from its bits and stuffing rule at the bid. Faults and
participation changes still require their own handling.

The `CanMac declaration <../ned/rodas.linklayer.can.mac.CanMac.html>`__
connects the controller to its queue and PHY. The `CanBus declaration
<../ned/rodas.physicallayer.wired.can.CanBus.html>`__ describes the shared
medium. Their `MAC handler <../cpp/CanMac_8cc.html>`__ and `bus handler
<../cpp/CanBus_8cc.html>`__ implement the event path. The `CAN architecture
<https://github.com/mgonzalezlopezudc/rodas/blob/11c27e61/doc/project/design/can-model-architecture.md>`__ and `module anatomy
<https://github.com/mgonzalezlopezudc/rodas/blob/11c27e61/doc/project/design/can-anatomy.md>`__ explain the ownership choices.

Try a change
------------

**Exercise.** Let two controllers bid for an idle bus with base-format
data frames. Which one reports ``canArbitrationLost``? Now delay the
release of ``0x080`` until ``0x100`` is already transmitting. Should
you see the same signal?

**Answer.** When both bid, compare the first three identifier bits.
They are ``000`` for ``0x080`` and ``001`` for ``0x100``. The latter
controller reads a dominant zero where it sent a one and reports the
loss. In the second run, the bus is already busy. The new frame must
wait even though it has higher priority. Neither controller lost an
arbitration in that exchange.

In :doc:`ch-can`, follow the winner to a receiver. The
:doc:`CAN filtering lab </showcases/can/filtering/doc/index>` gives
you two places to look for it.
