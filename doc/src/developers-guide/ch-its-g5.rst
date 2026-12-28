.. _dg:cha:its-g5:

.. _etsi-its-g5-architecture:

33. Tracing an ITS-G5 warning
=============================

.. figure:: figures/landscapes/dev-its-g5.webp
   :alt: Two golden arcs trace a warning from a road maintenance truck to a
         yellow hatchback and on to a white car.
   :align: center
   :width: 100%

A packet capture shows two transmissions of a road warning. Did the
radio repeat a frame, did a relay forward it, or did the originating
service send another reminder? Counting packets alone can’t tell you how
many events the application saw.

Follow one warning from the service that creates it to the service that
accepts it. A relay outside the target area can forward the packet
without acting on it. A receiver inside the area may already know about
the event.

.. figure:: figures/openings/dev-delivery.svg
   :alt: A station inside the target area can forward a received warning and also deliver it to a local service.
   :align: center
   :width: 100%

See :doc:`/users-guide/ch-its-g5` for radio settings and
:doc:`/users-guide/ch-cooperative-driving` for the traffic response.

.. important::

   The radio path below uses the :doc:`extended framework </COMPATIBILITY>`.
   Stock INET 4.8.0 supports a limited profile 1 path. It lacks the
   profile 2 radio and the admission checks for a projected exchange.

.. _dg:sec:itsg5:design-rationale:

Choose a point to inspect
-------------------------

In :ned:`ItsStation`, a facilities service interprets a message for
an application, the Basic Transport Protocol (BTP) identifies the
service by port, and GeoNetworking routes the packet by position.
The radio interface decides how and when to transmit it.

* If the wrong station acts on a warning, check the destination area
  and event identity before changing radio range.
* If the station never transmits, compare service submissions with
  channel access decisions and packet captures.
* If a mixed network loses contact, check both the radio format and
  the link-layer header used for that particular packet.

.. _dg:sec:itsg5:overview:

Follow one warning through the code
-----------------------------------

1. In ``src/rodas/applications/its/``, :cpp:`DenmService::submit()`
   creates a packet for a Decentralized Environmental Notification
   Message (DENM). Repeated submissions can describe the same event.
   Use the **action ID** to follow that event and the packet tree ID
   to follow one submission.
2. :cpp:`BtpSocket::prepareDatagram()` adds a request tag for port 2002.
   :cpp:`DenmService` adds :msg:`GeoNetworkingReq` with the destination,
   traffic class and remaining lifetime. :cpp:`Btp::submit()` inserts
   the four-byte BTP-B header and sets the next-header field.
3. :cpp:`GeoNetworking` adds 4 bytes of Basic Header, 8 bytes of
   Common Header and a 44-byte GeoBroadcast extended header. These
   56 bytes precede BTP. A station outside the target area can forward
   toward it without handing the warning to its own application.
4. :ned:`ItsG5Interface` selects a link format and contends for access.
   At an in-area receiver the packet can pass up through :cpp:`Btp`
   to :cpp:`DenmService` and also be eligible for further forwarding.

.. container::
   :name: id1

   .. raw:: html

      <figure class="route-map" aria-label="Where does the warning begin?">
        <p>Where does the warning begin?</p>
        <div class="path-label">Byte offsets from the start of this GeoBroadcast packet</div>
        <ol aria-label="Byte offsets from the start of this GeoBroadcast packet">
          <li>0–3<br>Basic header</li>
          <li>4–11<br>Common header</li>
          <li>12–55<br>GeoBroadcast header</li>
          <li>56–59<br>BTP-B</li>
        </ol>
        <p>The DENM starts at byte offset 60. If you are reading a link-layer capture, locate the first GeoNetworking byte before counting.</p>
      </figure>

For a concrete trace compare the captures and receiver counts in
:doc:`/showcases/wireless/itsg5/doc/denm`.

.. _dg:sec:itsg5:access:

Decide which frames can share a channel
---------------------------------------

Both profiles in the extended build use :cpp:`Ieee80211MgmtOcb` to
communicate without joining an access point. The MAC's hybrid
coordination function (:cpp:`Hcf`) manages priority-based contention.
Look in ``src/rodas/linklayer/ieee80211/itsg5/`` for profile-specific
decisions.

**Profile 1 (IEEE 802.11p)** sends legacy 10 MHz frames. Follow
:cpp:`Ieee80211LlcLpd` and :cpp:`QosRateSelection`. The local busy
ratio estimator merges intervals above its power threshold. Overlap
therefore counts once.

**Profile 2 (IEEE 802.11bd)** can select a legacy transmission or the
next-generation vehicular (NGV) format for each packet.

* :cpp:`ItsG5Llc` selects the legacy LLC/SNAP header for
  ``NON_NGV_10`` or an EtherType protocol discrimination (EPD)
  header for native NGV. Inspect :msg:`ItsG5TransmissionReq` and
  :par:`legacyEtherType`.
* :cpp:`ItsG5RateSelection` chooses the corresponding mode. NGV can
  insert training symbols (midambles) every 4, 8 or 16 symbols.
* :cpp:`ItsG5Tx` can send up to three additional copies of a group
  frame separated by short interframe spaces. :cpp:`ItsG5Mac` uses
  :msg:`ItsG5RepetitionTag` to suppress duplicates. These copies belong
  to one MAC exchange. Repeated DENM submissions start higher up.

When a packet waits at the interface, follow **decentralized congestion
control (DCC)** through :cpp:`IDataTransmissionAdmission` from
:cpp:`Hcf` to :cpp:`ItsG5Dcc`. First check ``isAvailable()`` for a
usable measurement. Then inspect ``canEverAdmit()``. An exchange that
exceeds 4 ms can never fit. A shorter one may still have to wait for
airtime under the 30 ms allowance in a rolling second. Check
``getEarliestStart()`` for the earliest time it can start.

Compare ``localChannelBusyRatio`` with ``effectiveChannelBusyRatio``
when global feedback is enabled. With CAM feedback, :cpp:`CamService`
also adjusts how often it generates Cooperative Awareness Messages
(CAMs). Count generated, transmitted and accepted messages separately,
as in :doc:`/showcases/wireless/itsg5/doc/congestion`.

.. _dg:sec:itsg5:geonet-btp:

Locate a forwarding or delivery decision
----------------------------------------

In ``src/rodas/networklayer/geonetworking/``, EtherType ``0x8947``
identifies GeoNetworking. Its next-header field identifies the protocol
inside, such as BTP-A or BTP-B. The extended header depends on the
delivery method. A beacon adds 24 bytes, a single-hop broadcast 28 bytes
and a GeoBroadcast 44 bytes. :cpp:`GeoNetworkingHeaderSerializer`
handles the wire fields. :msg:`GeoNetworkingReq` and
:msg:`GeoNetworkingInd` carry metadata between modules.

Outside the destination, greedy forwarding seeks a neighbor closer
to its center. When no such neighbor exists, inspect the setting for
storing and carrying a packet until forwarding becomes possible.
Inside the area check the sequence history, remaining hop limit and
rate limits before expecting a rebroadcast.

In ``src/rodas/transportlayer/btp/``, :cpp:`Btp` matches ports to
gate pairs. A received packet reaches the service through
:cpp:`BtpSocket::ICallback`. Port registration for a dissector tells
the inspector how to interpret the payload. Socket binding determines
which service receives it.

.. _dg:sec:itsg5:facilities:

Read the service payload
------------------------

The facilities codecs use the unaligned Packed Encoding Rules (UPER)
for ASN.1 data. Start with ``CamCodec.cc`` or ``DenmCodec.cc`` for
position reports and warnings. Their typed :msg:`CamPacket` and
:msg:`DenmPacket` chunks use :cpp:`ItsFacilitiesPacketSerializer`.

The intersection map (MAPEM, port 2003) and signal phase and timing
(SPATEM, port 2004) services use ``MapemCodec.cc`` and ``SpatemCodec.cc``.
They send :cpp:`BytesChunk` payloads. :cpp:`InfrastructureProtocolDissector`
interprets those bytes for inspection.

.. _dg:sec:itsg5:extending:

Add a service to a station
--------------------------

Use :cpp:`CamService` as a starting point for single-hop broadcasts.
Create a simple module with :gate:`lowerLayerOut` and :gate:`lowerLayerIn`,
a :cpp:`BtpSocket` member and a :cpp:`BtpSocket::ICallback` implementation.
Connect the gates to a matching pair on :ned:`Btp` and add the port at
the **same index** in :par:`localPorts`. In this example ``port`` is an
unused port chosen consistently for sender and receiver.

.. code-block:: c++

   void MyItsService::initialize(int stage)
   {
       if (stage == INITSTAGE_LAST) {
           socket.setOutputGate(gate("lowerLayerOut"));
           socket.setCallback(this);
           socket.bind(port);
       }
   }

   void MyItsService::sendShbMessage(const Ptr<const Chunk>& payload)
   {
       auto *packet = new Packet("MyItsMsg", payload);
       socket.prepareDatagram(packet, port);
       auto geo = packet->addTag<GeoNetworkingReq>();
       geo->setTrafficClass(2);
       geo->setLifetime(SimTime(1));
       socket.send(packet);
   }

Return ``NUM_INIT_STAGES`` from ``numInitStages()`` so the module
reaches ``INITSTAGE_LAST``. Pass incoming socket messages to
``socket.processMessage()``, handle the packet in ``socketDataArrived()``
and close the socket at teardown. For packet inspection, register the
payload protocol in the BTP-B port protocol group.

A new geographic forwarding method also needs a network header, a
serializer, a dissector and a printer. Follow outgoing requests in
:fun:`processRequest()`, incoming packets in :fun:`processReceivedPacket()`
and forwarding decisions in ``GeoNetworkingForwarding.cc``.


Distinguish three kinds of repetition
-------------------------------------

The :doc:`DENM lab </showcases/wireless/itsg5/doc/denm>` can produce several
transmissions for one event. The `DENM service declaration
<../ned/rodas.applications.its.DenmService.html>`__ and `GeoNetworking
declaration <../ned/rodas.networklayer.geonetworking.GeoNetworking.html>`__
lead to the `service handler <../cpp/DenmService_8cc.html>`__ and routing
implementation. The `stack record <https://github.com/mgonzalezlopezudc/rodas/blob/11c27e61/doc/project/design/its-g5-model-architecture.md>`__,
`module anatomy <https://github.com/mgonzalezlopezudc/rodas/blob/11c27e61/doc/project/design/its-g5-anatomy.md>`__ and `road user message design
<https://github.com/mgonzalezlopezudc/rodas/blob/11c27e61/doc/project/design/its-g5-vam.md>`__ explain their separate responsibilities.

.. list-table:: Which identity changes when you see another transmission?
   :header-rows: 1
   :class: observation-table

   * - Operation
     - What to compare with the original
   * - First event trigger
     - Record the action ID assigned by the DENM service.
   * - First GeoBroadcast
     - Record the originator and the network sequence number.
   * - Local radio copy
     - Same network packet and transmitter, different transmission time.
   * - Forwarding by a relay
     - Same network packet, different transmitter.
   * - Timed service repetition
     - Same action ID, new network sequence number.

The last three rows describe different ways to see another transmission.
A relay can forward a packet even if the source never repeats the warning.

The action ID identifies the warning across service repetitions. Originator
and GeoBroadcast sequence identify a network packet. Radio copies and relay
transmissions need their transmitter and time too. At the receiver, a known
action may be updated without becoming a new event.

**Exercise.** Set the event source's ``repetitionInterval`` to 0 s instead
of 250 ms, keeping the event, topology and radio configuration fixed. What
should change?

**Answer.** The service no longer makes timed repeat submissions for that
event. The initial submission and the event identity remain. Relaying or MAC
copies can still yield multiple transmissions, and changing traffic can alter
contention. Check service submission records and network sequence numbers as
well as radio captures. Repeated service submissions after disabling them, or
an originator changing its action ID on an ordinary repeat, would contradict
this interpretation.

Continue to :doc:`/verification-guide/ch-correctness` to turn a predicted
observation into a check with an explicit failure condition.
