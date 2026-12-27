.. _dg:cha:modeling:

Translating a protocol into a model
===================================

.. figure:: figures/landscapes/dev-modeling.webp
   :alt: A model builder places a chip in a miniature car with two wired
         controllers. Its full-size counterpart stands on the quay outside.
   :align: center
   :width: 100%

In the CAN arbitration lab, two frames can become ready together, yet only
one begins transmission. The simulator must order the bids and report the
winner. It does not need to schedule every bit of an undisturbed frame as a
separate event. This chapter follows one frame to show where those decisions
belong.

The `CanMac declaration <../ned/rodas.linklayer.can.mac.CanMac.html>`__
connects the controller to its queue and PHY. The `CanBus declaration
<../ned/rodas.physicallayer.wired.can.CanBus.html>`__ describes the shared
medium. Their `MAC handler <../cpp/CanMac_8cc.html>`__ and `bus handler
<../cpp/CanBus_8cc.html>`__ implement the event path. The `CAN architecture
<https://github.com/mgonzalezlopezudc/rodas/blob/11c27e61/doc/project/design/can-model-architecture.md>`__ and `module anatomy
<https://github.com/mgonzalezlopezudc/rodas/blob/11c27e61/doc/project/design/can-anatomy.md>`__ explain the ownership choices.

A frame across four boundaries
------------------------------

Suppose frames with base identifiers ``0x080`` and ``0x100`` become ready
at the same time. The frame identifier and payload are data. The queue's
waiting packets, the MAC's current attempt and the bus's current phase are
state. Configuration supplies, among other things, bit rates and filter rules.
A timer schedules a future change in state. A signal lets an observer record a
change without taking ownership of the state.

.. code-block:: text

   Time             Owner         Change or observation
   release          application   sends packet and CAN request
   before access    queue         retains the waiting request
   arbitration      MAC + bus     bid, select 0x080, report loss for 0x100
   frame end        bus + MAC     report transmission and receive outcome
   after reception  receiver MAC  emit packetReceivedFromLower, then filter

The exact times depend on the configuration and competing traffic. Follow
``canArbitrationLost`` for the losing attempt and ``packetReceivedFromLower``
for the receiver's pre-filter observation. Application delivery is a separate
observation. The bus must schedule arbitration and phase changes because other
nodes can act at those boundaries. The PHY can calculate the length of an
undisturbed frame from its bits and stuffing rule at the bid. Faults and
participation changes still require their own handling.

Try a change
------------

In the :doc:`CAN filtering lab </showcases/can/filtering/doc/index>`, compare
``VirtualChannelFiltering`` with ``UnfilteredComparison``. Predict which
traffic reaches the legacy ECU application when its ``acceptanceFilter`` is
cleared. The input traffic and bus bit rates are unchanged. The application
can now receive additional valid frames, while the receiver's pre-filter
observation is still made before the filter. Counts at different layers need
not agree.

**Answer.** The filter affects upward delivery, not the creation of the
sender's frames. A trace showing a frame delivered above a rejecting filter,
or a changed arbitration order when only the receiver's filter changes,
would expose a model or experiment error. Check that the same seed and
traffic are used before attributing a difference to the filter. Continue with
:doc:`ch-can` to follow the acknowledgement and ISO-TP boundaries.
