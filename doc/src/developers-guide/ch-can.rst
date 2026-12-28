.. _dg:cha:can:

.. _can-and-iso-tp-architecture:

29. Following a frame through CAN and ISO-TP
============================================

.. figure:: figures/landscapes/dev-can.webp
   :alt: Four yellow blocks on a laptop match the four segments of a diagnostic
         message shown along a van’s CAN bus.
   :align: center
   :width: 100%

The sender wins arbitration. The receiving controller reports a frame.
The receiving application sees nothing. Before you look for a fault on
the bus, check where the receiver counted the frame. Its first signal
fires before the acceptance filter runs.

Trace one application submission through arbitration to the receiving
application. For CAN frame formats and the ISO-TP transport protocol,
see :doc:`/users-guide/ch-can`.

.. figure:: figures/openings/dev-frame-path.svg
   :alt: The sender queues frame 0x080. It wins arbitration against 0x100 and passes the receiver’s filter.
   :align: center
   :width: 100%

.. _dg:sec:can:design-rationale:

How RODAS accounts for bits without scheduling every bit
--------------------------------------------------------

Two eight-byte frames can occupy the bus for different lengths of time.
A long run of equal bits forces the sender to insert extra bits. In
exact mode, :cpp:`CanPhy` accounts for them when it calls
:cpp:`CanBitTiming::computeFrameDuration()` for a bid. For CAN FD and
CAN XL, check the nominal and data rates separately.

:cpp:`CanBus` collects competing bids during the arbitration window.
It compares arbitration bits most significant first. At the first
difference a dominant zero wins over a recessive one. The bus schedules
phase boundaries and handles faults, acknowledgements and intermission.
The simulation can account for bit positions without creating a separate
simulation event for every bit on an undisturbed bus.

.. _dg:sec:can:overview:

Where to change the model
-------------------------

Start under ``src/rodas/``. The network description in ``node/can/``
connects four parts.

* ``applications/canapp/`` creates the payload and addressing tags.
* ``transportlayer/isotp/`` segments long messages and reassembles them.
* ``linklayer/can/`` selects queued frames, controls retries and filters
  arrivals. The MAC owns the transmit and receive error counters.
* ``physicallayer/wired/can/`` computes wire times, injects faults and
  decides which nodes share the bus.

Protocol registration uses ``can::protocol`` and ``isotp::protocol``.
If a new field appears in memory but is missing in a trace, follow the
header serializer, protocol dissector and printer. SocketCAN export
also passes through :cpp:`CanSocketCanPcapRecorderHelper`.

.. _dg:sec:can:pipeline:

Trace a frame from application to receiver
------------------------------------------

.. container::
   :name: id1

   .. raw:: html

      <figure class="route-map" aria-label="Two ways to reach the CAN transmit queue">
        <p>Two ways to reach the CAN transmit queue</p>
        <div class="path-label">Direct request · one application frame</div>
        <ol aria-label="Direct request · one application frame">
          <li class="device ecu">CanApp supplies the payload</li>
          <li>CanReq identifies the frame</li>
          <li class="device queue">Queue waits for bus access</li>
        </ol>
        <div class="path-label">Long diagnostic message · several frames</div>
        <ol aria-label="Long diagnostic message · several frames">
          <li class="device client">Application supplies IsoTpReq</li>
          <li>ISO-TP adds a CanReq to each segment</li>
          <li class="device queue">Each segment enters the same queue</li>
        </ol>
        <p>After the queue, both paths use the same controller and physical layer. At the receiver, count individual frames before reassembly and complete messages after it.</p>
      </figure>

1. :cpp:`CanApp` adds :msg:`CanReq` to a packet and selects the CAN
   interface with :msg:`InterfaceReq`. With :par:`useIsoTp`, it supplies
   :msg:`IsoTpReq` instead. :msg:`DispatchProtocolReq` directs the packet
   to the appropriate protocol.
2. :cpp:`IsoTp` uses a Single Frame for a short message. For a longer
   one it creates a First Frame followed by Consecutive Frames. Each
   segment has its own :msg:`CanReq` and must win access to the bus.
3. :ned:`PacketQueue` can order requests by CAN priority.
   :ned:`CanLatestValueQueue` replaces a waiting value with a newer one
   for the same frame format, identifier and remote-request flag.
4. With the default :par:`reselectOnRetry`, :cpp:`CanMac` leaves the
   original queued while bidding with a copy. It replaces :msg:`CanReq`
   on that copy with :msg:`CanFrameHeader` and sends ``CAN_SIG_ARB_BID``
   through :cpp:`CanPhy`. The winner emits ``packetSentToLower``.
5. The receiving MAC emits ``packetReceivedFromLower`` before checking
   :cpp:`CanAcceptanceFilter`. An accepted frame goes up with
   :msg:`CanInd` and :msg:`InterfaceInd`. To count delivered messages,
   inspect the receiving application after filtering and reassembly.

.. _dg:sec:can:state-machines:

Interpret the state changes
---------------------------

.. container::
   :name: id2

   .. raw:: html

      <figure class="route-map" aria-label="One arbitration, three state histories">
        <p>One arbitration, three state histories</p>
        <div class="path-label">Shared bus</div>
        <ol aria-label="Shared bus">
          <li>IDLE</li>
          <li>ARBITRATION</li>
          <li>DATA</li>
        </ol>
        <div class="path-label">Brake ECU · 0x080</div>
        <ol aria-label="Brake ECU · 0x080">
          <li class="device ecu">Ready to send</li>
          <li>BIDDING</li>
          <li>TRANSMITTING</li>
        </ol>
        <div class="path-label">Powertrain ECU · 0x100</div>
        <ol aria-label="Powertrain ECU · 0x100">
          <li class="device ecu">Ready to send</li>
          <li>BIDDING</li>
          <li>WAITING_BUS_IDLE</li>
        </ol>
        <p>Compare the final states at the same instant. The bus carries the brake frame while the other controller waits. After the frame and intermission, the next arbitration can begin.</p>
      </figure>

The powertrain controller records ``canArbitrationLost``. This loss
leaves the transmit error counter unchanged. With queue reselection,
a new, higher-priority frame in that controller's queue can take the
waiting frame's place at the next opportunity.

To interpret ``canTxDelay``, inspect ``currentFrameStartTime`` at
``CAN_SIG_TX_ACKED``. With ``reselectOnRetry`` enabled, a lost or
deferred bid decrements the attempt count. If it returns to zero,
the next bid starts the timer again. For a frame that lost twice
before its first transmission, the wait appears in ``queueingTime``.
See :doc:`the first round in numbers </users-guide/ch-reading-results>`.

**After a fault**, inspect the transmit and receive error counters
(TEC and REC) and ``canErrorState``. A bus-off controller stops
participating. Once a restart is requested, the MAC counts occurrences
of eleven recessive bits reported by ``CAN_SIG_RECESSIVE_SEQ``.
At 128 occurrences it clears the counters, restores active status and
sends the updated port configuration.

**During a segmented transfer**, distinguish ``WAIT_FC`` on the sender
from ``WAIT_CF`` on the receiver. The first waits for a Flow Control
frame (timer ``N_Bs``). The second waits for the next Consecutive Frame
(timer ``N_Cr``). In ``SEND_CF``, the sender also respects the minimum
separation requested by the receiver.

.. _dg:sec:can:extending:

Writing Custom Applications and Extending Layers
------------------------------------------------

To write a custom CAN or ISO-TP application, subclass :cpp:`ApplicationBase`
(or ``ClockUserModuleMixin<ApplicationBase>``), resolve the CAN interface ID
from :cpp:`IInterfaceTable` at ``INITSTAGE_APPLICATION_LAYER``, and register
the protocol to receive frames. This example sends eight data bytes
in a base-format CAN FD frame with bit rate switching. It assumes
the configured interface supports that format.

.. code-block:: c++

   void MyCanApp::initialize(int stage)
   {
       ApplicationBase::initialize(stage);
       if (stage == INITSTAGE_APPLICATION_LAYER) {
           auto *ift = getModuleFromPar<IInterfaceTable>(par("interfaceTableModule"), this);
           auto *ie = ift->findInterfaceByName(par("interfaceName").stringValue());
           if (!ie)
               throw cRuntimeError("CAN interface not found");
           interfaceId = ie->getInterfaceId();
           registerProtocol(can::protocol, gate("socketOut"), gate("socketIn"));
       }
   }

   void MyCanApp::sendCanFrame(uint32_t id, const std::vector<uint8_t>& bytes)
   {
       if (id > 0x7ff || bytes.size() != 8)
           throw cRuntimeError("Expected an 11-bit ID and eight bytes");
       auto *packet = new Packet("MyCanFrame");
       packet->insertAtBack(makeShared<BytesChunk>(bytes));
       auto req = packet->addTag<can::CanReq>();
       req->setFrameFormat(can::CAN_FBFF);
       req->setCanId(id);
       req->setBrs(true);
       req->setDlc(8);
       auto dispatch = packet->addTag<DispatchProtocolReq>();
       dispatch->setProtocol(&can::protocol);
       dispatch->setServicePrimitive(SP_REQUEST);
       packet->addTag<PacketProtocolTag>()->setProtocol(&can::protocol);
       packet->addTag<InterfaceReq>()->setInterfaceId(interfaceId);
       send(packet, "socketOut");
   }

On receive, inspect :msg:`CanInd` (or :msg:`IsoTpInd` when registering
:cpp:`isotp::protocol`) on incoming :cpp:`Packet` objects.

To change queue selection, replace :ned:`IPacketQueue` and preserve
the pull contract with the active MAC. For changes to :ned:`ICanMac`,
:ned:`ICanPhy` or :ned:`ICanBus`, follow :msg:`CanSignal` in both
directions. Include the port configuration and lifecycle messages
when checking a replacement.


Acknowledge, then filter
------------------------

The :doc:`filtering lab </showcases/can/filtering/doc/index>` observes traffic
at both the controller and application. The `CanMac NED declaration
<../ned/rodas.linklayer.can.mac.CanMac.html>`__ exposes
``acceptanceFilter``. Follow receive and acknowledgement handling in the
`MAC <../cpp/CanMac_8cc.html>`__ and `bus <../cpp/CanBus_8cc.html>`__.
The `architecture record <https://github.com/mgonzalezlopezudc/rodas/blob/11c27e61/doc/project/design/can-model-architecture.md>`__ and
`anatomy <https://github.com/mgonzalezlopezudc/rodas/blob/11c27e61/doc/project/design/can-anatomy.md>`__ give the surrounding contracts.

.. list-table:: Where can the same frame be observed?
   :header-rows: 1
   :class: observation-table

   * - Observation
     - What it tells you
   * - ACK on the bus
     - At least one eligible receiver acknowledged the frame.
   * - ``packetReceivedFromLower``
     - This MAC received the frame from its lower layer.
   * - Filter match
     - The identifier passes this MAC’s acceptance rule.
   * - Application receipt
     - The packet reached the application. For ISO-TP, check reassembly too.

An acknowledgement says an eligible receiver received the frame correctly.
It does not promise that this receiver's application accepted its identifier
or completed a segmented message. The receiver signal precedes the filter.

**Exercise.** Compare ``VirtualChannelFiltering`` with
``UnfilteredComparison``, which clears the filters on all four receivers.
Keep the sender settings and seed fixed. Predict the effect on the
legacy ECU at the MAC and at the application.

**Answer.** More correctly received traffic can reach that ECU's upper layer.
The sender's configured identifiers, payloads and rates are unchanged. Check
both ``packetReceivedFromLower`` and application receipt, not just a capture.
In a 0.2 s release-build run, the legacy MAC observed 190 frames in each
configuration. Its application received 20 with filtering and 190 without.
If a rejected frame reaches the upper layer, inspect the filter match and the
configuration used by that run. ISO-TP delivery additionally needs all
segments and their flow-control exchange.

A CAN filter decides which received frames move up the stack. In
:doc:`ch-flexray`, a decision at the transmitter determines which version
of a sample goes on the wire.
