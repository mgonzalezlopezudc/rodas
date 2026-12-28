.. _dg:cha:flexray:

.. _flexray-architecture:

30. Inside a FlexRay controller
===============================

.. figure:: figures/landscapes/dev-flexray.webp
   :alt: A red car passes through bands of sunlight. A cutaway shows one sample
         on the wire and another still in the controller.
   :align: center
   :width: 100%

The host writes sample 42 before the first bit goes out. Why does the frame
still carry sample 41?

The controller selects the value **at the start of the static slot**.
Transmission begins later, at the action point. Check the write time
against the slot boundary. See :doc:`/users-guide/ch-flexray` for the
schedule and cluster setup.

.. figure:: figures/openings/dev-slot-boundary.svg
   :alt: At slot start the controller selects sample 41. The host writes 42 before transmission starts, but the outgoing frame still carries 41.
   :align: center
   :width: 100%

.. _dg:sec:flexray:design-rationale:

Three timing decisions
----------------------

* **Local clocks.** A microtick is one tick of a node's oscillator.
  The schedule uses larger units called macroticks. Two clocks with
  different drift can reach the same macrotick at different simulation
  times. :fun:`elapsedMicroticks()` distributes the rate correction
  across the cycle using integer arithmetic.
* **Changing a transmission in progress.** A dynamic frame can end
  with a variable-length Dynamic Trailing Sequence (DTS). A collision
  or a disconnected branch can also cut a signal short. The PHY, star
  and fault link propagate transmission updates (``txUpdate``) so the
  receiver can revise the end of a signal already in flight.
* **Tied events.** An arrival and the receiver's slot boundary can fall
  at the same simulation time. OMNeT++ scheduling priorities let the
  controller see the arrival before it evaluates the slot.

.. _dg:sec:flexray:overview:

Find the component that owns the state
--------------------------------------

Start in ``src/rodas/linklayer/flexray/`` for the schedule and controller,
``src/rodas/physicallayer/wired/flexray/`` for the wire, and
``src/rodas/applications/flexray/`` for host behavior.

Suppose the host can send in static slot 3 on channel A in every
cycle. It selects a buffer with four numbers in order. The slot is
3, channel A is 0, the repetition period is 1 cycle and the offset
is 0. Changing the channel to 1 would select a separate buffer for B
if one is configured.

.. container::
   :name: id1

   .. raw:: html

      <figure class="route-map" aria-label="Which buffer receives the update?">
        <p>Which buffer receives the update?</p>
        <div class="path-label">Sender · slot 3 on channel A</div>
        <ol aria-label="Sender · slot 3 on channel A">
          <li class="device ecu">Host sets FlexRayReq</li>
          <li class="device controller">Controller updates buffer (3, 0, 1, 0)</li>
          <li>Controller selects data for the slot</li>
        </ol>
        <div class="path-label">On a successful transmission</div>
        <ol aria-label="On a successful transmission">
          <li>Channel A carries the frame</li>
          <li>Receiver decodes it</li>
          <li class="device ecu">Host gets the payload and FlexRayInd</li>
        </ol>
        <p>The local clock determines when the controller selects the data. The request names a repeating schedule. The indication reports the actual cycle number, slot and channel of the received frame.</p>
      </figure>

* :cpp:`FlexRayClusterConfiguration` validates the cluster XML and
  supplies per-node parameters and transmit slot descriptions.
* :cpp:`FlexRayController` owns the buffers, timers and per-channel
  state. Start with ``FlexRayController.cc`` for lifecycle and static
  slots. The files ending in ``Dynamic.cc``, ``Wakeup.cc``,
  ``Startup.cc`` and ``Sync.cc`` handle the corresponding phases.
* :cpp:`FlexRayClockCorrection` pairs timing samples from even and odd
  cycles. Its fault-tolerant midpoint calculation limits the influence
  of extreme measurements when estimating offset and rate corrections.
* :cpp:`FlexRayPhy` encodes the frame and samples incoming bits. It
  detects collisions and delegates wakeup detection to
  :cpp:`FlexRayWakeupDetector`. Follow :cpp:`FlexRayActiveStar` or
  :cpp:`FlexRayFaultLink` for branch changes and injected faults.

.. _dg:sec:flexray:poc:

Follow the controller from startup to a slot write
--------------------------------------------------

Protocol Operation Control (POC) governs when the controller may
transmit. From ``READY``, a node can wake a sleeping channel, help
establish a new schedule (coldstart), or join an existing one. Check
for ``NORMAL_ACTIVE`` before looking for a periodic transmission.
A node in ``NORMAL_PASSIVE`` can still receive.

.. list-table:: Read the controller state before interpreting bus silence
   :header-rows: 1
   :class: observation-table

   * - State or phase
     - What to inspect
   * - READY
     - Has the host issued a wakeup or run command?
   * - WAKEUP_LISTEN or WAKEUP_SEND
     - Is the driver listening for activity or sending the wakeup pattern?
   * - Coldstart or integration
     - Is the node initiating a schedule or checking startup frames from other nodes?
   * - NORMAL_ACTIVE
     - Which buffers and channels can transmit in this cycle?
   * - NORMAL_PASSIVE
     - Look for received frames and clock corrections while transmission is inhibited.
   * - HALT
     - Find the failure that stopped communication before inspecting the queue.

These are checkpoints in :cpp:`FlexRayController::State`. Its 17 states
also distinguish the intermediate listening, retry and consistency checks.
A joining controller need not pass through every state.

For a static slot 3 configured on both channels, follow these events.

1. :cpp:`FlexRayDemoApp` sends **one request per channel**. The
   :msg:`FlexRayReq` identifies slot 3, channel 0 (A) or 1 (B), and
   the cycle repetition and offset. A newer write can replace the value
   waiting in the same buffer.
2. At the slot boundary the controller calls :fun:`assembleFrame()`.
   Each channel gets a five-byte header and a three-byte frame CRC.
   A write after assembly can affect a later eligible cycle.
3. At the action point, the PHY sends the encoded
   :cpp:`FlexRayWireSignal`. Each receiving node samples on its own
   clock and reports the decoded frame to its controller.
4. Compare the receiver's channel and cycle in :msg:`FlexRayInd`.
   Two channel arrivals can carry the same application update.

.. _dg:sec:flexray:timing:

Clock Synchronization and Event Priority Ordering
-------------------------------------------------

:cpp:`FlexRayController::handleStartOperation()` requires an
:ned:`OscillatorBasedClock` with ``useFutureEventSet = true`` and a
:ned:`ConstantDriftOscillator` with a ``25ns`` nominal microtick.

The PHY and the controller use that clock differently. :cpp:`FlexRayPhy`
counts four local microticks per bit, nominally 100 ns.
:cpp:`FlexRayController` schedules slot boundaries through
:fun:`timeAtMacrotick()`. It spreads the active rate correction across
the cycle. In odd cycles it also applies the offset correction linearly
from ``pOffsetCorrectionStart`` to the end of the cycle.

At the same timestamp OMNeT++ processes smaller priority numbers
first. A PHY indication at priority −5 therefore precedes a static
boundary at +10. This ordering only resolves ties.

.. list-table:: Scheduling priorities in the FlexRay model
   :header-rows: 1
   :widths: 35 15 50

   * - Message / Timer
     - Priority
     - Purpose
   * - :cpp:`FlexRayWireSignal`
     - ``-20``
     - Wire signal arrival and ``txUpdate`` shortening
   * - :cpp:`FlexRayPhy` wire/TX timers
     - ``-10``
     - Bit-level encoding/decoding milestones
   * - :cpp:`FlexRayPhy` idle/pattern timers
     - ``-9``
     - Idle detection, collision, and wakeup qualification
   * - :cpp:`FlexRayPhyEvent`
     - ``-5``
     - PHY-to-controller indications (``REFERENCE``, ``DECODED``, ``FRAME_SENT``)
   * - ``dynamicTimers[2]``
     - ``9``
     - Per-channel dynamic minislot boundaries
   * - ``boundaryTimer`` / ``wakeupTimer`` / ``startupTimer``
     - ``10``
     - Static slot, cycle, NIT, wakeup, and startup boundaries

.. _dg:sec:flexray:messages:

Headers, Tags, and Internal Signals
-----------------------------------

* :msg:`FlexRayHeader` identifies the frame, payload size in two-byte
  words and cycle. It includes an 11-bit header CRC. The separate
  :msg:`FlexRayTrailer` carries a 24-bit frame CRC.
* :msg:`FlexRayCommandReq` controls configuration, the driver, wakeup,
  permission to coldstart, run and halt. :msg:`FlexRayStatusInd` reports
  state changes to the host. A :msg:`FlexRayReq` updates a data buffer.
* :cpp:`FlexRayPhyCommand` and :cpp:`FlexRayPhyEvent` carry instructions
  and indications between the controller and the PHY.

.. _dg:sec:flexray:extending:

Writing Custom Host Applications and Extending the Controller
-------------------------------------------------------------

Implement :ned:`IFlexRayHost` with :gate:`flexrayIn` and
:gate:`flexrayOut` gates. In the C++ application, derive from
:cpp:`ApplicationBase` and register ``flexrayProtocol`` to receive
indications from the controller.

.. code-block:: c++

   void MyFlexRayHost::initialize(int stage)
   {
       ApplicationBase::initialize(stage);
       if (stage == INITSTAGE_APPLICATION_LAYER)
           registerProtocol(flexrayProtocol, gate("flexrayIn"), SP_INDICATION);
   }

   void MyFlexRayHost::sendCommand(FlexRayHostCommand cmd, int ch)
   {
       auto *msg = new Message("FlexRayCmd");
       auto req = msg->addTag<FlexRayCommandReq>();
       req->setCommand(cmd);
       req->setChannel(ch);
       auto dispatch = msg->addTag<DispatchProtocolReq>();
       dispatch->setProtocol(&flexrayProtocol);
       dispatch->setServicePrimitive(SP_REQUEST);
       send(msg, "flexrayOut");
   }

   void MyFlexRayHost::writeSlot(int slotId, int ch, const std::vector<uint8_t>& evenBytes)
   {
       auto *pkt = new Packet("FlexRayData", makeShared<BytesChunk>(evenBytes));
       auto req = pkt->addTag<FlexRayReq>();
       req->setSlotId(slotId);
       req->setChannel(ch);
       auto dispatch = pkt->addTag<DispatchProtocolReq>();
       dispatch->setProtocol(&flexrayProtocol);
       dispatch->setServicePrimitive(SP_REQUEST);
       send(pkt, "flexrayOut");
   }

The example assumes a buffer configured for every cycle (repetition
one, offset zero). Set both fields for a multiplexed buffer. Use an
even number of bytes and exactly ``2 * payloadWords`` for a dynamic
slot. To invalidate a buffer, send an empty packet with
``invalidate = true``.

For a new application, use the host interface above. If you change the
controller itself, trace commands through :fun:`handleHostCommand()` and
data through :fun:`assembleFrame()`, :fun:`receiveFrame()` and
:fun:`deliverFrame()`.


Exercise the assembly boundary
------------------------------

The :doc:`workload lab </showcases/flexray/workloads/doc/index>` places a
release on either side of slot 3 assembly. The `controller declaration
<../ned/rodas.linklayer.flexray.FlexRayController.html>`__ identifies the
module. Follow ``assembleFrame()`` and ``FRAME_SENT`` in the `controller
handler <../cpp/FlexRayController_8cc.html>`__. The `design record
<https://github.com/mgonzalezlopezudc/rodas/blob/11c27e61/doc/project/design/flexray-model-architecture.md>`__ and `module anatomy
<https://github.com/mgonzalezlopezudc/rodas/blob/11c27e61/doc/project/design/flexray-anatomy.md>`__ explain buffer ownership and versions.

Imagine two successive samples, 41 and 42. These labels help us follow
the writes. The workload lab has two counters. Its application starts
with sample 0, and the first write to this buffer creates version 1.
For example, the seventh write carries sample 6 in buffer version 7.

.. list-table:: A write between assembly and transmission
   :header-rows: 1
   :class: observation-table

   * - When
     - Controller state
   * - Before the slot
     - The host writes sample 41 to the buffer.
   * - Slot boundary
     - The controller assembles a frame containing 41.
   * - Before the action point
     - The host writes 42. The assembled frame still contains 41.
   * - Action point
     - The controller hands the frame containing 41 to the PHY.
   * - ``FRAME_SENT``
     - Only the version just sent can be retired.

The last step matters for a single-shot buffer. A newer write must remain
available for a later eligible slot. The recorder in the workload lab records
application, buffer and wire events. Match their slot and channel as well as
their time.

**Exercise.** Change the stream phase from 204 µs in ``PhaseBefore`` to
207 µs as in ``PhaseAfter``. The schedule and 5 ms period remain fixed.
Which frame can first contain the new release?

**Answer.** Follow the write just after 30 ms. Add the host start offset
of 3 µs to each phase and compare the result with assembly at 30.208 ms.

* **PhaseBefore.** Adding 3 + 204 µs gives a release at 30.207 ms.
  Version 7 is ready with 1 µs to spare.
* **PhaseAfter.** Adding 3 + 207 µs gives a release at 30.210 ms.
  The controller has already selected version 6. Version 7 must wait
  for the next eligible slot.

At 30.208 ms the sender can select a version while ECU 2 is still
joining. To check reception too, move to the lab's measurement window.
At 100.208 ms the controller selects version 21 in ``PhaseBefore``
and version 20 in ``PhaseAfter``. Look for samples 20 and 19,
respectively, in ECU 2's ``accepted`` rows at 100.243 ms.

What if the value in that buffer came from another bus? In
:doc:`ch-automotive-extensions`, follow a brake command across a gateway
and check which slot can carry it.
