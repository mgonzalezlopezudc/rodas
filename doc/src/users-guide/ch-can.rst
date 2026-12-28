.. _ug:cha:can:

.. _controller-area-network-can-and-iso-tp:

3. Competing for the CAN bus
============================

.. figure:: figures/landscapes/can.webp
   :alt: An engineer connects a diagnostic tablet to a parked car. Three
         controllers share the same pair of CAN wires.
   :align: center
   :width: 100%

The rear car has a brake command ready. At the same instant, the
powertrain controller, which manages propulsion, has a status update.
On LIN each would wait for a header. On the **Controller Area Network
(CAN)** both can start as soon as the bus is free.

Imagine putting a probe across the pair of wires. You might expect
to see a collision followed by two retries. Instead you see one
complete brake frame and, a little later, the status update. The
first few bits of the brake frame did two jobs. They identified the
data for listeners and settled who could continue transmitting.

.. _ug:sec:can:theory:

How the bus chooses a sender
----------------------------

A CAN frame is visible to every node on the bus. A receiver can use
the identifier to decide whether to pass the data to its application.
For example, the brake and dashboard controllers might both subscribe
to wheel speed. The sender needs no list of subscribers.

The receiver measures the voltage difference between the two wires.
This helps reject noise picked up by both wires.
On the shared pair, a **dominant** zero overrides a **recessive** one.
With two senders, the bus value is the logical AND of the transmitted
bits. Each sender reads the bus as it transmits. During **arbitration**
a sender that writes one but reads zero stops and listens.

Give the brake command identifier ``0x080`` and the powertrain update
``0x100``. These example assignments give braking precedence. The bus
has no knowledge of the functions behind the numbers. Read the two
11-bit identifiers from the most significant bit on the left.

.. container::
   :name: id1

   .. raw:: html

      <figure class="bit-chart" aria-label="Two senders compete for the bus">
        <p>Two senders compete for the bus</p>
        <div>Brake · 0x080</div>
        <div class="bits" style="--cells: 11">
          <span class="bit">0</span><span class="bit">0</span><span class="key">0</span><span class="bit">1</span><span class="bit">0</span><span class="bit">0</span><span class="bit">0</span><span class="bit">0</span><span class="bit">0</span><span class="bit">0</span><span class="bit">0</span>
        </div>
        <div>Powertrain · 0x100</div>
        <div class="bits" style="--cells: 11">
          <span class="bit">0</span><span class="bit">0</span><span class="other">1</span><span class="idle"></span><span class="idle"></span><span class="idle"></span><span class="idle"></span><span class="idle"></span><span class="idle"></span><span class="idle"></span><span class="idle"></span>
        </div>
        <div>Bus value</div>
        <div class="bits" style="--cells: 11">
          <span class="bit">0</span><span class="bit">0</span><span class="key">0</span><span class="bit">1</span><span class="bit">0</span><span class="bit">0</span><span class="bit">0</span><span class="bit">0</span><span class="bit">0</span><span class="bit">0</span><span class="bit">0</span>
        </div>
        <p>Compare the third column. The bus carries the brake controller’s zero. The powertrain controller reads a different bit from the one it sent and stops transmitting.</p>
      </figure>

The brake frame continues with its original bits intact. This is
**non-destructive arbitration**. The smaller number wins here
because both frames have the same identifier format. With an extended
29-bit identifier, compare the leading 11 bits and arbitration control
bits before the extension. A raw integer comparison can give the wrong
order.

Why the same number of bytes can take longer
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Receivers use signal transitions to keep their sampling clocks aligned.
In the dynamically stuffed part of a frame, five equal bits in a row
cause the transmitter to insert the opposite bit. The receiver removes
the inserted bit before passing on the data. A run of zeros therefore
uses more wire time than alternating zeros and ones.

Turn this around and use a measured delay to count inserted bits.
At 500 kbit/s each bit takes 2 µs. In the
:doc:`stuffing experiment </showcases/can/bitstuffing/doc/index>`,
replacing eight ``0xAA`` bytes with eight ``0x00`` bytes adds 26 µs,
or 13 bit times. Counting runs in the payload alone can give a
different answer. The change also alters the checksum and the runs
that span field boundaries.

.. container::
   :name: id2

   .. raw:: html

      <figure class="signal-chart" aria-label="First release to reception at 500 kbit/s">
        <p>First release to reception at 500 kbit/s</p>
        <div class="measure"><strong>Stuffing disabled</strong><span>214 µs · 107 bit times</span></div>
        <div class="track" aria-hidden="true">
          <span class="wire" style="--span: 87.705%"></span>
        </div>
        <div class="measure"><strong>Eight 0xAA bytes</strong><span>218 µs · 109 bit times</span></div>
        <div class="track" aria-hidden="true">
          <span class="wire" style="--span: 87.705%"></span>
          <span class="wait" style="--span: 1.639%"></span>
        </div>
        <div class="measure"><strong>Eight 0x00 bytes</strong><span>244 µs · 122 bit times</span></div>
        <div class="track" aria-hidden="true">
          <span class="wire" style="--span: 87.705%"></span>
          <span class="wait" style="--span: 12.295%"></span>
        </div>
        <p>The striped part is the time added by stuffing. The two payloads add 2 and 15 bits respectively. Their difference is 13 bits. These intervals end at reception, before the next transmission can start.</p>
      </figure>

.. _ug:sec:can:generations:

Which frame format should I use?
--------------------------------

Our later brake command fits in eight bytes. A maintenance tool
reading 512 bytes makes a different demand. We could divide the
message into many small frames, or send larger frames and make
other traffic wait longer for each one. The choice also depends on
which formats the attached controllers understand.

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

On trucks and buses, **J1939** assigns meanings to parts of an
extended CAN identifier. A **parameter group number** (PGN) tells
a receiver how to interpret the data. Take this example from the
broadcast format, known as PDU2.

.. container::
   :name: id4

   .. raw:: html

      <figure class="route-map" aria-label="Reading the J1939 identifier 0x0CF00400">
        <p>Reading the J1939 identifier 0x0CF00400</p>
        <div class="path-label">From the most significant bit to the least significant</div>
        <ol aria-label="From the most significant bit to the least significant">
          <li>3 bits<br>Priority 3</li>
          <li>18 bits<br>Group 0x0F004</li>
          <li>8 bits<br>Source 0x00</li>
        </ol>
        <p>Here the middle field identifies parameter group 61444. The final byte tells you which controller sent it.</p>
      </figure>

To decide which format applies, count bytes from the right. Skip
the source (00) and the next byte (04). The third byte is the format
byte, here 0xF0 (240). Values of 240 and above indicate PDU2.

For values below 240, J1939 uses the PDU1 format.
The byte just before the source then holds a destination address.
Replace that byte with zero when calculating the PGN.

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

.. container::
   :name: id5

   .. raw:: html

      <figure class="route-map" aria-label="A brake command on a two-node CAN bus">
        <p>A brake command on a two-node CAN bus</p>
        <div class="path-label">Brake ECU · sending</div>
        <ol aria-label="Brake ECU · sending">
          <li class="device ecu">Application queues frame 0x110</li>
          <li class="device mac">Controller wins access</li>
          <li class="device phy">Physical layer drives the bus</li>
        </ol>
        <div class="path-label">Powertrain ECU · receiving</div>
        <ol aria-label="Powertrain ECU · receiving">
          <li class="device phy">Physical layer reads the bits</li>
          <li class="device mac">Controller validates the frame</li>
          <li class="device ecu">Application receives the payload</li>
        </ol>
        <p>The receiver acknowledges a valid frame on the bus. Its acceptance filter decides separately whether to pass the payload up. In the example below, both controllers participate even though only one application sends data.</p>
      </figure>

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
phase at 2 Mbit/s. The powertrain application sends no data.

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
A zero send count silences the application. The CAN controller still
acknowledges valid frames. For a ready-made three-node network, see :doc:`/README`.

.. _ug:sec:can:arbitration:

Priority Arbitration, Non-Preemptive Blocking, and Bit-Stuffing
---------------------------------------------------------------

Now let the powertrain application send too. A brake command becomes
ready one bit after the powertrain frame has won access. The brake
controller cannot join an arbitration that has already ended. It
waits for the frame to finish, an example of **non-preemptive
blocking**. Even the best possible identifier cannot shorten that wait.

To explain a late command, start at its release. How much of the
current frame remains? After the intermission between frames, which
message does the local queue offer? Which other controllers compete
with it? Only after those waits do we count the command's own time
on the wire. In the :doc:`coexistence study
</showcases/can/coexistence/doc/index>`, a large CAN XL frame can
push the observed delay past the control message's entire 1 ms
period. Move the release relative to the background traffic to see
this effect.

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

Suppose the dashboard needs wheel speed but has no use for a
diagnostic reply. The dashboard controller can still check that
reply on the wire and acknowledge it. Its **acceptance filter**
decides whether to deliver a copy to the application. Configure
:par:`acceptanceFilter` on :ned:`CanMac`. An empty value accepts everything. Separate rules with a
comma or semicolon. In ``id/mask``, each one in the mask selects a bit
that must match. Omitting the mask requires an exact match.

For 11-bit identifiers, the first line accepts ``0x110`` and ``0x200``
through ``0x20F``. On an extended frame these masks examine only the
low 11 bits. The second matches CAN XL identifier ``0x100``, virtual
channel ``0x02`` and acceptance field ``0x00001000``.

.. code-block:: ini

   *.powertrainEcu.can[0].mac.acceptanceFilter = "0x110/0x7FF, 0x200/0x7F0"
   *.anotherReceiver.can[0].mac.acceptanceFilter = "0x100/0x7FF@0x02/0xFF:0x00001000/0xFFFFFFFF"

A receiver can also ask for a value. In Classical CAN a remote
transmission request (RTR) names the identifier of the data frame
the requester wants. Set :par:`rtr` on the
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
``REC``). A node starts **error active**. In Classical CAN its active
error flag consists of six dominant bits. In a stuffed field this breaks
the stuffing rule, alerting the other nodes.

At 128 on either counter the node becomes **error passive**. Its own
error flag can no longer drive the bus dominant. Above 255 on the
transmit counter it enters **bus-off** and
stops participating.

In the :doc:`fault example </showcases/can/errorconfinement/doc/index>`
each injected transmit error adds eight to TEC. The 16th and 32nd
failures reach the two thresholds. Other errors can follow different
rules. For example, an isolated error-passive sender missing an ACK
need not progress to bus-off.

.. container:: message-path
   :name: id6

   Follow the transmitter through the injected errors

   #. **Start · TEC = 0** The transmitter is error active.
   #. **16 failures · TEC = 128** The transmitter becomes error passive. It can still send frames.
   #. **32 failures · TEC = 256** The transmitter enters bus-off and stops sending.

   These counts assume eight points per error and no successes between
   errors. What would happen if the first success came immediately after
   failure 16?

For a repeatable demonstration, choose the exact frames that fail
using :par:`errorFrameSchedule` or :par:`rxErrorFrameSchedule` on
:ned:`CanPhy`. Use :par:`overloadFrameSchedule` to insert overload
frames. For random faults, investigate :par:`frameErrorRate` and
:par:`faultModel` (``"ber"`` or Gilbert-Elliott ``"burst"``).
The model supports bit, stuffing, CRC, form and acknowledgement faults.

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

With normal addressing, a Classical CAN **Single Frame** carries up to
seven message bytes. The first byte identifies the frame type and length.
For a longer message, follow the exchange in both directions.

1. The **First Frame** announces the total length and carries the first
   bytes. The sender starts its ``N_Bs`` timer while it awaits permission.
2. A **Flow Control** reply says whether to proceed, wait or abort.
   The block size sets how many frames may follow before another reply.
   ``STmin`` sets the minimum separation.
3. **Consecutive Frames** carry the rest. A four-bit sequence number
   helps the receiver detect a missing segment. Its ``N_Cr`` timer limits
   the wait for the next one.

.. container:: message-path diagnostic-path
   :name: id8

   Permission travels in the opposite direction to data

   #. **Tester · 0x7E0** Send the First Frame and wait.
   #. **ECU · 0x7E8** Grant a block of up to four frames, at least 2 ms apart.
   #. **Tester · 0x7E0** Send up to four Consecutive Frames.

   If more bytes remain after the block, return to the permission step.
   These identifiers and timing settings come from IsoTpDiagnostics.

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

.. admonition:: Exercise · One message, how many frames?

   The tester sends 512 bytes over CAN FD with 64-byte data fields.
   The First Frame uses two bytes for the transport header. Each
   Consecutive Frame needs one. With ``blockSize = 4``, how many frames
   should the listening body ECU count in both directions?

   **Count data first.** After 62 bytes there are 450 left. Seven
   frames of 63 bytes carry only 441, so we need eight Consecutive
   Frames. The receiver grants permission twice, once for each block
   of four. The body application sees **1 + 8 + 2 = 11 frames**.
   The powertrain application gets **one reassembled message**.

The receiver also requests a minimum separation of 2 ms with
``stMin = 2``. A capture can therefore contain quiet time even when
the tester has more data ready.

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

In Qtenv, check :ned:`CanMac` for the controller's error state and
counters (``ACTIVE|PASSIVE|BUS_OFF T:<tec> R:<rec>``). Read the current
phase on :ned:`CanBus` (``IDLE|ARB|DATA|ERR|OVL|IFS``). To watch
arbitration on the 2D canvas, attach
:ned:`AutomotiveBusCanvasVisualizer` (``busType = "CAN"``). It shows who
bids, wins and loses, along with the latest identifiers sent and
received.

To record a SocketCAN capture for Wireshark (DLT 227), set
``*.*Ecu.recordPcap = true`` for :ned:`CanNode` instances whose names
end in ``Ecu``. The node configures :ned:`PcapRecorder` with
``CanSocketCanPcapRecorderHelper``. Use the capture for arrival times.
Compare it with queue delay, arbitration losses, retransmissions and
error counters to explain an unexpected gap.

.. _ug:sec:can:next:

Follow a complete transfer
--------------------------

If a sender reports success but the host sees no packet, inspect the
:doc:`controller's acceptance filter </developers-guide/ch-can>`. In
:doc:`the two-frame test </developers-guide/ch-test-management>` you can
work out which receiver acknowledged a frame it chose to discard.

The :doc:`diagnostic showcase </showcases/can/isotp/doc/index>`
lets you match a message to its frames in a capture. To measure
the delay of a single frame, we need one more piece of information.
A frame waiting in a queue is invisible on the bus. In
:doc:`ch-reading-results` we will recover that wait from two vectors
before turning to the reserved slots of :doc:`ch-flexray`.
