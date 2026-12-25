.. _ug:cha:can:

Controller Area Network (CAN) and ISO-TP
========================================

.. figure:: figures/openings/bus-priority.svg
   :alt: Both controllers send two zeros. On the third identifier bit the brake controller sends zero and the engine controller sends one. The brake frame continues.
   :align: center
   :width: 100%

Three electronic control units (ECUs) share a pair of wires. The brake
controller and the engine controller both want to send. How can one
continue transmitting while the other stops, without corrupting the
winner's frame?

A **Controller Area Network** (CAN) uses a frame identifier to describe
the data and resolve this competition. After looking at the bits on the
bus, we will configure two nodes, follow one transfer and see how a
diagnostic message can span many frames.

.. _ug:sec:can:theory:

How the bus chooses a sender
----------------------------

A CAN frame is visible to every node on the bus. A receiver can use
the identifier to decide whether to pass the data to its application.
For example, the brake and dashboard controllers might both subscribe
to wheel speed. The sender needs no list of subscribers.

On the shared pair, a **dominant** zero overrides a **recessive** one.
With two senders, the bus value is the logical AND of the transmitted
bits. Each sender reads the bus as it transmits. During **arbitration**
a sender that writes one but reads zero stops and listens.

Consider two data frames with 11-bit identifiers. Read from the left.

.. code-block:: text

   Brake        0x080    0 0 0 1 0 0 0 0 0 0 0
   Powertrain   0x100    0 0 1                    waits
   Bus                   0 0 0 1 0 0 0 0 0 0 0
                             ^ first difference

The first two bits match. On the third, powertrain sees a zero and
withdraws. The brake frame continues with its original bits intact.
This is **non-destructive arbitration**. The smaller number wins here
because both frames have the same identifier format. With an extended
29-bit identifier, compare the leading 11 bits and arbitration control
bits before the extension. A raw integer comparison can give the wrong
order.

.. figure:: figures/can_arbitration_and_generations.png
   :align: center
   :width: 100%
   :alt: A sender that writes a one but reads a zero loses arbitration. The winning frame continues.

   Follow the first differing bit in the arbitration example. The frame
   formats below it share the bus access mechanism.

Why the same number of bytes can take longer
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Receivers use signal transitions to keep their sampling clocks aligned.
In the dynamically stuffed part of a frame, five equal bits in a row
cause the transmitter to insert the opposite bit. The receiver removes
the inserted bit before passing on the data. A run of zeros therefore
uses more wire time than alternating zeros and ones.

At 500 kbit/s a nominal bit lasts 2 µs. In the
:doc:`stuffing experiment </showcases/can/bitstuffing/doc/index>`, changing
eight data bytes from ``0xAA`` to ``0x00`` adds 26 µs. The difference
includes changes to the checksum bits, so payload length alone cannot
predict the exact duration.

.. figure:: figures/can_bit_timing_and_stuffing.png
   :align: center
   :width: 100%
   :alt: Receivers sample the difference between wire levels. Inserted bits keep long runs of equal bits from hiding timing edges.

   A shows how a differential receiver rejects noise common to both
   wires. B shows where a bit is sampled. C compares the extra bits
   added to two payloads. CAN XL uses fixed stuffing in the data phase.

.. _ug:sec:can:generations:

Which frame format should I use?
--------------------------------

**Classical CAN** carries up to eight bytes. The base and extended
formats use 11-bit and 29-bit identifiers respectively. A remote frame
requests a value by identifier.

**CAN FD** (Flexible Data Rate) increases the payload limit to 64 bytes.
With bit rate switching (``brs``) enabled, arbitration still uses the
nominal rate and data can travel faster. Above eight bytes, the data
length code (DLC) selects 12, 16, 20, 24, 32, 48 or 64 bytes.

**CAN XL** carries up to 2,048 bytes. Its priority identifier is
separate from its virtual network identifier (VCID), service data unit
type (SDT) and acceptance field (AF). This lets an application select
traffic independently of its bus priority. Fixed stuffing in the fast
data portion makes its length predictable for a given payload size.

.. list-table:: Comparison of supported CAN frame formats in RODAS
   :header-rows: 1
   :widths: 18 14 14 22 32

   * - Format
     - :par:`frameFormat`
     - Payload
     - Bitrate
     - Key capabilities
   * - Classical CAN
     - ``"cbff"``, ``"ceff"``
     - 0–8 B
     - Single (:par:`nominalBitrate`)
     - 11-bit or 29-bit ID, Remote Frames (``RTR``), dynamic 5-bit stuffing
   * - CAN FD
     - ``"fbff"``, ``"feff"``
     - 0–64 B
     - Dual with :par:`brs` (:par:`fdDataBitrate`)
     - Non-linear DLC, Error State Indicator (``ESI``), dynamic data + fixed CRC stuffing
   * - CAN XL
     - ``"xl"``
     - 1–2048 B
     - Dual (:par:`xlDataBitrate`)
     - 11-bit Priority ID, 8-bit ``VCID``, ``SDT``, 32-bit ``AF``, fixed stuffing in the data phase

.. figure:: figures/can_frame_and_j1939.svg
   :align: center
   :width: 100%
   :alt: The CAN FD header signals a change of bit rate. A J1939 identifier carries priority, message information and the sender address.

   In A, the bit rate switch (BRS) marks the change to the fast data
   phase. Six dominant bits in an active error flag interrupt the frame.
   B shows how a heavy vehicle using J1939 encodes priority, message
   type and source address in a 29-bit identifier.

.. _ug:sec:can:overview:

From an application to the shared bus
-------------------------------------

A :ned:`CanNode` represents one ECU. Start at its application and follow
one frame through the diagram. A node can have several applications and
more than one CAN interface.

1. :ned:`CanApp` submits a message. If the application uses :ned:`IsoTp`,
   that transport layer can divide the message into several frames.
2. The transmit queue in :ned:`CanInterface` chooses which waiting
   frame to offer. By default :ned:`PacketQueue` uses
   ``CanIdPacketComparator`` to order frames by arbitration priority.
3. :ned:`CanMac` competes for access. :ned:`CanPhy` calculates frame
   timing from the bits, stuffing rules and selected rates.
4. :ned:`CanBus` resolves simultaneous bids and accounts for errors,
   overload frames and the gaps between transmissions. RODAS schedules
   events at the boundaries of these phases.
5. The receiving controller checks the frame and applies its acceptance
   filter. If needed, :ned:`IsoTp` reassembles the application message.

See the :doc:`developer guide </developers-guide/ch-can>` for the
signals and tags exchanged at each step.

.. figure:: figures/can_architecture.svg
   :align: center
   :width: 100%
   :alt: CAN nodes, a diagnostic tester and a traffic monitor share a bus. Each node has a local queue and controller.

   The diagnostic tester and the other controllers share the same bus.
   The sniffer records the traffic so you can compare the sequence of
   frames with the messages an application receives.

.. _ug:sec:can:topology:

Building a CAN Bus Network
--------------------------

Connect the first CAN interface on each :ned:`CanNode` to the same
:ned:`CanBus`. The ``++`` gives each controller its own connection to
the shared bus.

.. code-block:: ned

   import rodas.node.can.CanNode;
   import rodas.physicallayer.wired.can.CanBus;

   network SimpleCanBus
   {
       submodules:
           bus: CanBus;
           brakeEcu: CanNode {
               @display("p=120,80;i=automotive/realistic/ecu");
           }
           powertrainEcu: CanNode {
               @display("p=320,80;i=automotive/realistic/ecu");
           }
       connections:
           brakeEcu.cang[0] <--> bus.port++;
           powertrainEcu.cang[0] <--> bus.port++;
   }

Set the bus and both interfaces to 500 kbit/s in ``omnetpp.ini``.
The brake controller sends five CAN FD frames with a faster data
phase at 2 Mbit/s. The powertrain controller only listens.

.. code-block:: ini

   [General]
   network = SimpleCanBus
   sim-time-limit = 50ms
   *.bus.nominalBitrate = 500kbps
   *.*Ecu.can[0].bitrate = 500kbps
   *.*Ecu.can[0].phy.fdDataBitrate = 2Mbps

   *.brakeEcu.numApps = 1
   *.brakeEcu.app[0].frameFormat = "fbff"
   *.brakeEcu.app[0].canId = 0x110
   *.brakeEcu.app[0].brs = true
   *.brakeEcu.app[0].payloadLength = 64B
   *.brakeEcu.app[0].startTime = 1ms
   *.brakeEcu.app[0].sendInterval = 10ms
   *.brakeEcu.app[0].sendCount = 5
   *.powertrainEcu.numApps = 1
   *.powertrainEcu.app[0].sendCount = 0

Check ``powertrainEcu.app[0].packetReceived:count`` for five frames.
The receiver uses the same bit rates. A zero send count makes it a
listener. For a ready-made three-node network, see :doc:`/README`.

.. _ug:sec:can:arbitration:

Priority Arbitration, Non-Preemptive Blocking, and Bit-Stuffing
---------------------------------------------------------------

There are two competitions. First, the interface chooses a frame from
its own queue. Then the bus chooses among interfaces. A command may
wait behind a frame that has already started, even if the command has
the highest priority. This is **non-preemptive blocking**.

For a particular message, separate the remaining time on an occupied
bus, time spent waiting for other contenders and the message's own
wire time. Include the required intermission between frames. In the
:doc:`coexistence study </showcases/can/coexistence/doc/index>`, the
largest observed delay with CAN XL background traffic exceeds the
control message's 1 ms period. Change the start phase to see how much
of the previous frame is still on the wire.

For periodic sensor reports, you may prefer the latest value to a
backlog. The following queue replaces an unsent packet with a new one
having the same frame format, identifier and remote-request flag.

.. code-block:: ini

   *.*Ecu.can[0].queue.typename = "CanLatestValueQueue"

Choose :par:`stuffingMode` on :ned:`CanPhy` according to the question.
Use ``"exact"`` to include the effect of the data and CRC bits on
timing. The ``"average"`` and ``"worst-case"`` modes estimate this
cost. Use ``"none"`` as a reference without dynamic stuffing.
Mandatory fixed stuff bits still occupy time.

To check the sampling point and oscillator tolerance, enable
:par:`enableBitTimingCheck` on :ned:`CanPhy`. To account for propagation
delay in the bus timing checks, set :par:`enablePropagationDelay` on
:ned:`CanBus`.

.. _ug:sec:can:filtering:

Hardware Acceptance Filtering, RTR, and One-Shot Mode
-----------------------------------------------------

Set :par:`acceptanceFilter` on :ned:`CanMac` to select frames for
delivery. An empty value accepts everything. Separate rules with a
comma or semicolon. In ``id/mask``, each one in the mask selects a bit
that must match. Omitting the mask requires an exact match.

For 11-bit identifiers, the first line accepts ``0x110`` and ``0x200``
through ``0x20F``. On an extended frame these masks examine only the
low 11 bits. The second matches CAN XL identifier ``0x100``, virtual
channel ``0x02`` and acceptance field ``0x00001000``.

.. code-block:: ini

   *.powertrainEcu.can[0].mac.acceptanceFilter = "0x110/0x7FF, 0x200/0x7F0"
   *.anotherReceiver.can[0].mac.acceptanceFilter = "0x100/0x7FF@0x02/0xFF:0x00001000/0xFFFFFFFF"

For on-demand polling with Classical CAN, set :par:`rtr` on the
requesting :ned:`CanApp` and :par:`autoReplyRtr` on the responder.
Both use the same identifier.

By default, :ned:`CanMac` retries after a transmission error, including
a missing acknowledgement. Set :par:`oneShotMode` to suppress these
retries. A controller that loses arbitration can still bid again, as the
:doc:`polling and retry showcase </showcases/can/rtroneshot/doc/index>`
demonstrates.

.. _ug:sec:can:errors:

Error Detection, Fault Confinement, and Fault Injection
-------------------------------------------------------

A controller can detect a bit mismatch, a stuffing violation, a
checksum (CRC) failure, a malformed field or a missing acknowledgement.
An acknowledgement means at least one peer validated the transmission.
It gives no assurance that a particular application accepted the data.

``CanMac`` tracks transmit and receive errors separately (``TEC`` and
``REC``). A node starts **error active**. At 128 on either counter it
becomes **error passive**, so its own error flag cannot drive the bus
dominant. Above 255 on the transmit counter it enters **bus-off** and
stops participating.

In the :doc:`fault example </showcases/can/errorconfinement/doc/index>`
each injected transmit error adds eight to TEC. The 16th and 32nd
failures reach the two thresholds. Other errors can follow different
rules. For example, an isolated error-passive sender missing an ACK
need not progress to bus-off.

.. figure:: figures/can_error_states.png
   :align: center
   :width: 100%
   :alt: As error counters rise, a transmitter can move from error active to error passive and then to bus-off.

   A fault changes the sender's and receiver's counters differently.
   Follow the transmit error counter to see when the sender stops.

In RODAS, you can inject bit, stuff, CRC, form, and ACK faults directly through
:ned:`CanPhy` using :par:`frameErrorRate`, :par:`faultModel` (``"ber"`` or
Gilbert-Elliott ``"burst"``), or deterministic schedules
(:par:`errorFrameSchedule`, :par:`rxErrorFrameSchedule`,
:par:`overloadFrameSchedule`).

.. figure:: /showcases/can/errorconfinement/doc/media/tec_error_state.png
   :align: center
   :width: 100%
   :alt: A 32-error burst isolates the sender for 3.04 ms. A 16-error burst ends with recovery on the next successful transmission.

   In the upper run the transmitter goes bus-off at 6.458 ms and
   returns at 9.498 ms after counting 128 groups of eleven recessive
   bits. In the lower run the next success brings TEC from 128 to 127.
   It can transmit again without waiting for bus-off recovery.

.. _ug:sec:can:isotp:

How a diagnostic message crosses the bus
----------------------------------------

A diagnostic tester can ask an engine ECU for an identifier or a block
of data using Unified Diagnostic Services (UDS). The ISO transport
protocol (ISO-TP, ISO 15765-2) divides a large message into CAN frames
and reassembles them at the receiver. The default receive buffer in
``IsoTp`` is 65,535 bytes.

.. figure:: figures/can_isotp_sequence.png
   :align: center
   :width: 100%
   :alt: A short message fits in a single frame. A long transfer starts with a First Frame and a Flow Control reply.

   The tester uses ``0x7E0`` and the engine controller replies on
   ``0x7E8``. Compare the short exchange in A with the additional
   permission and data frames in B.

With normal addressing, a Classical CAN **Single Frame** carries up to
seven message bytes. The first byte identifies the frame type and length.
For a longer message, follow panel B.

1. The **First Frame** announces the total length and carries the first
   bytes. The sender starts its ``N_Bs`` timer while it awaits permission.
2. A **Flow Control** reply says whether to proceed, wait or abort.
   The block size sets how many frames may follow before another reply.
   ``STmin`` sets the minimum separation.
3. **Consecutive Frames** carry the rest. A four-bit sequence number
   helps the receiver detect a missing segment. Its ``N_Cr`` timer limits
   the wait for the next one.

Run a 512-byte transfer
~~~~~~~~~~~~~~~~~~~~~~~

Use the `three-node CAN example <https://github.com/mgonzalezlopezudc/rodas/tree/main/examples/can>`_.
Both endpoints contain :ned:`IsoTp` and set ``useIsoTp = true`` on
:ned:`CanApp`. The tester sends data on identifier ``0x7E0`` and listens
for Flow Control on ``0x7E8``. The powertrain ECU reverses those roles.
The body ECU records frames without reassembling them.

.. code-block:: sh

   cd examples/can
   rodas --release -u Cmdenv -c IsoTpDiagnostics -r 0
   opp_scavetool query -l -T s -f 'name =~ "packetReceived:count"' \
       results/IsoTpDiagnostics-*.sca

The powertrain application receives **one message**. The body application
receives **eleven frames**. The First Frame carries 62 of the 512 bytes.
The remaining 450 bytes need eight Consecutive Frames. With
``blockSize = 4`` the receiver sends two Flow Control replies. The
``stMin = 2`` setting requests a 2 ms minimum separation.

To change the experiment, adjust the receiver's ``blockSize`` or
``stMin``. A block size of zero lets the sender finish after the first
permission. ``nBsTimeout`` and ``nCrTimeout`` set the timers described
above. ``nWftMax`` limits repeated wait requests. For extended addressing,
set ``extendedAddressing`` and ``targetAddress``. To fill unused data
bytes, set ``paddingEnabled`` and ``paddingByte``.

Choose an application
~~~~~~~~~~~~~~~~~~~~~

* To read one diagnostic value, use :ned:`UdsReadDataApp` over :ned:`IsoTp`.
  The client requests a data identifier with service ``0x22``. A server
  with a matching fixed value returns a positive response (``0x62``).
* To model a J1939 message on a truck or bus, use :ned:`J1939App`.
  The 29-bit identifier carries priority, the type of data and the
  source address. For an addressed message (PDU1), the low byte of
  the parameter group number (``pgn``) is zero. Its place in the frame
  identifier carries the destination. For a global message (PDU2),
  that byte belongs to the group number.
* To send a physical quantity such as wheel speed, use :ned:`CanSignalApp`.
  The receiver converts the encoded integer to a value in physical units
  using ``raw * factor + offset``. The helper
  ``python/rodas/automotive/dbc.py`` reads layouts from a CAN database
  (``.dbc``). For fixed, already encoded bytes use :ned:`CanDataApp`.
  See :doc:`ch-automotive-platform` for an example.

.. _ug:sec:can:results:

Inspection, PCAP Recording, and Statistics
------------------------------------------

In Qtenv, :ned:`CanMac` displays its live error state and counters
(``ACTIVE|PASSIVE|BUS_OFF T:<tec> R:<rec>``) and :ned:`CanBus` displays its
current bus phase (``IDLE|ARB|DATA|ERR|OVL|IFS``). You can also attach
:ned:`AutomotiveBusCanvasVisualizer` (``busType = "CAN"``) to overlay live
arbitration bids, wins, losses, and latest transmitted/received IDs directly on
the 2D network canvas.

To record a SocketCAN capture for Wireshark (DLT 227), set
``*.*Ecu.recordPcap = true`` for :ned:`CanNode` instances whose names
end in ``Ecu``. The node configures :ned:`PcapRecorder` with
``CanSocketCanPcapRecorderHelper``. Use the capture for arrival times.
Compare it with queue delay, arbitration losses, retransmissions and
error counters to explain an unexpected gap.

.. _ug:sec:can:next:

Follow a complete transfer
--------------------------

Use the :doc:`diagnostic showcase </showcases/can/isotp/doc/index>` to
compare one message with the frames needed to deliver it. For a bus
that reserves transmission opportunities in advance, see :doc:`ch-flexray`.
