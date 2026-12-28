.. _ug:cha:lin:

.. _local-interconnect-network-lin:

2. Polling a door switch with LIN
=================================

.. figure:: figures/landscapes/lin.webp
   :alt: A passenger presses the window switch. A cutaway of the door shows the
         signal wire linking the switch to the window motor controller.
   :align: center
   :width: 100%

Before the journey starts, the passenger presses the window switch.
Inside the door, a small controller has a change to report. What keeps
it from sending straight away?

On a **Local Interconnect Network (LIN)** the switch shares a signal
wire with other devices. The group is called a **cluster**. One
controller, the **master**, owns the timetable. It starts an exchange
by sending a **header** that names the data it wants. A device assigned
to supply those data, the **publisher**, answers. Other devices can
listen to the same reply.

Suppose the master alternates between the door and the mirror, giving
each 10 ms. Mark the door headers at 0, 20 and 40 ms. A change at
19 ms has just 1 ms to wait for the next header. Move the change to
21 ms and it waits 19 ms. We have accounted for almost a full round
of delay before sending a single data bit.

To finish the calculation we need the length of the exchange. We will
use a 19.2 kbit/s cluster. RODAS models the schedule, frame timing and
responses. The electrical description explains why the header takes
the form it does.

.. _ug:sec:lin:theory:

How a node learns the bit time
------------------------------

A LIN transmitter pulls the wire low to send a dominant zero. When all
transmitters release the line, it rises to a recessive one. The low bit
rate and gradual voltage transitions help limit radiated noise.

A door module can use a relatively imprecise local clock because the
master sends a timing reference with each header.

1. The **break** holds the line low for at least 13 bit times and then
   releases it. A normal serial byte can have at most nine consecutive
   low bits including the start bit. The longer pulse marks a new frame.
2. The **sync byte** ``0x55`` alternates zeros and ones. Its first and
   fifth falling edges span eight bit times. Divide that interval by
   eight to estimate the bit time for this frame.

.. container::
   :name: id1

   .. raw:: html

      <figure class="bit-chart" aria-label="Measuring the sync byte on the wire">
        <p>Measuring the sync byte on the wire</p>
        <div>Start bit, eight data bits sent low bit first, then stop bit</div>
        <div class="bits" style="--cells: 10">
          <span class="key">0</span><span class="bit">1</span><span class="key">0</span><span class="bit">1</span><span class="key">0</span><span class="bit">1</span><span class="key">0</span><span class="bit">1</span><span class="key">0</span><span class="bit">1</span>
        </div>
        <p>Each highlighted zero starts with a falling edge. Count the eight intervals from the start of the first zero to the start of the last. At 19.2 kbit/s they span about 417 µs, or 52 µs per bit.</p>
      </figure>

How long does a poll take?
~~~~~~~~~~~~~~~~~~~~~~~~~~

Count from the start of the break to the end of the reply. A serial
byte occupies ten bit times once you include its start and stop bits.
The master sends the break and delimiter (14 nominal bit times), sync
byte (10) and protected identifier (10). That makes **34 bit times
before any data**. The publisher then supplies one to eight data bytes
and one checksum byte. The master can itself publish data, in which
case it sends both parts.

.. container::
   :name: id2

   .. raw:: html

      <figure class="signal-chart" aria-label="Who occupies the wire during a two-byte poll?">
        <p>Who occupies the wire during a two-byte poll?</p>
        <div class="measure"><strong>Header · master</strong><span>34 bit times</span></div>
        <div class="track" aria-hidden="true">
          <span class="wire" style="--span: 53.125%"></span>
        </div>
        <div class="measure"><strong>Response · selected publisher</strong><span>30 bit times</span></div>
        <div class="track" aria-hidden="true">
          <span class="gap" style="--span: 53.125%"></span>
          <span class="work" style="--span: 46.875%"></span>
        </div>
        <p>Both rows share a time axis. The master finishes the header before the publisher sends two data bytes and the checksum. With no pause between them, the exchange takes 64 bit times.</p>
      </figure>

A frame identifier occupies the low six bits of the **protected
identifier (PID)**. IDs 0–59 carry ordinary signals. The master uses
60 for diagnostic requests or a sleep command. A slave uses 61 for
a diagnostic response. The two high bits protect the identifier.
Number the bits from zero at the least significant end and compute
the two parity bits as follows.

.. math::

   P_0 = \text{ID}_0 \oplus \text{ID}_1 \oplus \text{ID}_2 \oplus \text{ID}_4, \qquad
   P_1 = \neg(\text{ID}_1 \oplus \text{ID}_3 \oplus \text{ID}_4 \oplus \text{ID}_5)

The parity bits let a receiver reject a damaged identifier. The response
has a separate checksum. Add the bytes, fold each carry back into the low
byte and invert the result. The **classic** checksum covers only the data.
The **enhanced** checksum also includes the protected identifier. Diagnostic
identifiers 60 and 61 use the classic checksum.

.. admonition:: A two-byte door response

   A door module sends ``0x11`` and ``0x22`` on frame ID ``0x12``
   at 19,200 bit/s.

   1. **Protect the identifier.** In the six-bit value ``010010``,
      bits 1 and 4 are set.

      .. math::

         P_0 = 0 \oplus 1 \oplus 0 \oplus 1 = 0, \qquad
         P_1 = \neg(1 \oplus 0 \oplus 1 \oplus 0) = 1

      Placing ``P0`` in bit 6 and ``P1`` in bit 7 gives
      ``PID = 0b1001_0010 = 0x92``.
   2. **Check the response.** With the enhanced checksum, add
      ``0x92 + 0x11 + 0x22 = 0xC5``. Inverting all eight bits
      gives ``0x3A``. If a sum reaches ``0x100``, subtract ``0xFF``
      before continuing.
   3. **Choose the slot duration.** The header takes 34 bit times.
      Each data byte and the checksum take ten bit times, including
      start and stop bits.

      .. math::

         T_{\text{nominal}} = \frac{34 + 10 \times (2 + 1)}{19{,}200\text{ bit/s}}
                            = \frac{64\text{ bits}}{19{,}200\text{ bit/s}}
                            \approx 3.333\text{ ms}

      The header takes about 1.771 ms and the response takes
      1.5625 ms. These are nominal times, before any response delay
      or extra idle time. A named schedule in RODAS
      needs a slot longer than :math:`1.4 \times T_{\text{nominal}}`,
      about 4.67 ms here. A 5 ms slot works if the configured response
      delay also leaves time to finish before the next header.

What happens when two doors change at once?
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

We have so far spent a full **slot**, the interval until the next
schedule entry, asking about one device. For a switch that seldom
changes, most of those replies repeat old information. What if the
master could ask both doors at once?

* In an **unconditional poll**, the master names one publisher. It
  expects a response even if the value has stayed the same.
* An **event-triggered poll** invites several publishers to speak only
  if their data changed. With no change the slot is quiet. With one
  change, byte zero of the reply identifies the publisher by its
  protected identifier. With two changes the replies collide. The
  master switches to a short schedule that polls each door in turn.
* For updates originating at the master, a **sporadic slot** serves
  the first pending item in a priority list. The master can leave the
  slot silent when its list is empty.

A sleep command suspends the schedule. A node can wake the cluster with
a dominant pulse. The timing settings below determine when polling resumes.

.. _ug:sec:lin:inet-model:

LIN Modeling in RODAS
---------------------

Open the network in ``examples/automotive/lin``. You will find one
:ned:`LinBus` connected to several :ned:`LinNode` instances, all in
``rodas.linklayer.lin``. The apparent star in the NED diagram represents
one shared wire. The bus module also plays the master. It sends a
header to every node, checks the response and distributes each valid
frame to all nodes while emitting ``linFrame``. This central observation
point lets us tell a missing reply from a collision or a corrupt reply.

Use a :ned:`LinNode` for each slave. Give a publisher a :par:`frameId`
or leave it at ``-1`` for a passive monitor. A publisher can replace
its data through the optional :gate:`dataIn` gate. The new payload
must have the same size.

Building a LIN body network
~~~~~~~~~~~~~~~~~~~~~~~~~~~

Connect each node's :gate:`bus` gate to a separate :gate:`port` on
the master. The ``++`` in the connections selects the next free port.

.. code-block:: ned

   import rodas.linklayer.lin.LinBus;
   import rodas.linklayer.lin.LinNode;

   network BodyLinCluster
   {
       submodules:
           master: LinBus {
               @display("p=120,120;i=automotive/realistic/controller");
           }
           door: LinNode {
               @display("p=280,80;i=automotive/realistic/door");
           }
           mirror: LinNode {
               @display("p=280,160;i=automotive/realistic/mirror");
           }
           monitor: LinNode {
               @display("p=420,120;i=automotive/realistic/monitor");
           }
       connections:
           door.bus <--> master.port++;
           mirror.bus <--> master.port++;
           monitor.bus <--> master.port++;
   }

For equal slots, put the frame IDs and data lengths in matching order
in ``omnetpp.ini``. This array form checks that the nominal frame time
plus the response delay fits with idle time to spare. Named XML tables
also enforce the 1.4 factor above.

.. code-block:: ini

   *.master.bitrate = 19200bps
   *.master.slotDuration = 10ms
   *.master.frameIds = [0x12, 0x23]
   *.master.dataLengths = [2, 4]

   *.door.frameId = 0x12
   *.door.data = [0x11, 0x22]
   *.mirror.frameId = 0x23
   *.mirror.data = [0xA1, 0xB2, 0xC3, 0xD4]
   *.monitor.frameId = -1

XML Schedule Tables, Event Collisions, and Sleep/Wake
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The equal slots above make the wait easy to predict. Now set
``*.master.schedule = xmldoc("body.xml")`` and follow the first
exchange in ``Scheduled``. Both doors have an update. In the XML,
start at event ``0x20``, follow ``resolve="doors"`` to
the two polls that settle the collision. The master then resumes
``normal``. Notice that the two doors have different slot lengths even
though their payloads are equally long.

.. container:: message-path door-poll

   The opening collision in Scheduled

   #. **0 ms** The master invites both doors to reply to ``0x20``. Their replies collide.
   #. **6 ms** The master polls ``0x12`` alone.
   #. **11 ms** The master polls ``0x23`` alone.
   #. **18 ms** The normal schedule resumes with the sporadic slot.

   The two individual polls add 5 + 7 = 12 ms to the wait for the sporadic
   slot. Find those durations in the doors schedule below.

.. code-block:: xml

   <lin>
       <frame id="0x12" length="2"/>
       <frame id="0x23" length="2"/>
       <frame id="1" length="1"/>
       <frame id="2" length="1"/>
       <frame id="7" length="1" checksum="classic"/>

       <schedule name="normal">
           <event id="0x20" members="0x12 0x23" resolve="doors" duration="6ms"/>
           <sporadic members="1 2" duration="6ms"/>
           <slot id="7" duration="8ms"/>
       </schedule>
       <schedule name="doors">
           <slot id="0x12" duration="5ms"/>
           <slot id="0x23" duration="7ms"/>
       </schedule>
       <schedule name="park">
           <sleep duration="10ms"/>
       </schedule>
       <schedule name="quiet">
           <sporadic members="1 2" duration="6ms"/>
       </schedule>
   </lin>

When editing the schedule, check these conditions.

* Leave idle time after the longest response in each slot. A named
  slot must exceed both the nominal frame duration plus the response
  delay and :math:`1.4 \times T_{\text{nominal}}`. Include every member
  of an event in its collision resolution table.
* Set :par:`eventId` on each participating :ned:`LinNode`. Use
  :par:`initiallyUpdated` if the node should respond to the first
  event header. Byte zero identifies the publisher by its protected ID.
* To change a payload at 5 ms, set :par:`dataUpdates` to
  ``[{time: 5ms, data: [1, 2]}]``. For a sporadic frame, use
  :par:`masterUpdates` on :ned:`LinBus`.
* Change :par:`activeSchedule` through :ned:`ScenarioManager`.
  The master switches at a slot boundary.
* A ``<sleep/>`` slot or inactivity for :par:`inactivityTimeout`
  (4–10 s) puts the cluster to sleep. A node can wake it at
  :par:`wakeTime` by driving the wire dominant for :par:`wakeDuration`
  (250 µs to 5 ms). The master waits :par:`wakeDelay` before polling again.

.. _ug:sec:lin:faults-and-ldf:

Fault Injection, Signal Packing (LDF), and Diagnostics
------------------------------------------------------

Use :ned:`LinNode` to compare two failures that both leave a subscriber
without fresh data.

- Set :par:`suppressResponse` to ``true`` to silence the publisher.
  :ned:`LinBus` records ``linMissingResponse`` when the slot ends.
  The master continues with the next slot.
- Set :par:`corruptChecksum` to ``true`` to flip the low bit of each
  checksum. The bus receives a reply, rejects it and emits
  ``linInvalidResponse``. Subscribers never see the corrupt bytes.

A **LIN Description File (LDF)** describes how signals occupy the bytes
of a frame. Use ``python/rodas/automotive/ldf.py`` to encode values in
physical units. It fills unused bits with ones. See
:doc:`ch-automotive-platform` for an example in which processing LIN
traffic competes with other work at the gateway.

Compare ``linHeader`` and ``linFrame`` on :ned:`LinBus` with
``linFrameReceived`` on each :ned:`LinNode`. If the counts differ, check
``linMissingResponse``, ``linInvalidResponse``, ``linCollision`` and
``linSleeping``. In Qtenv, enable :ned:`AutomotiveBusCanvasVisualizer`
with ``busType = "LIN"`` to see the header and response status and which
node sent the header.

.. _ug:sec:lin:next:

Compare valid silence with a fault
----------------------------------

.. admonition:: Exercise · Where did the fifth reply go?

   Run ``Nominal`` in ``examples/automotive/lin``. At 41 ms the master
   has sent five headers. The monitor has seen only four valid frames.
   Should you look for a failed publisher?

   **Check the clock first.** The last header starts at 40 ms.
   With 1 ms left, even the 1.771 ms header cannot finish. The run
   ends partway through a healthy exchange.

Now try ``Missing`` and ``Corrupt``. In each run the monitor receives
two frames. The master separates the causes. In ``Missing`` the door
stays silent twice. In ``Corrupt`` the mirror replies twice with an
invalid checksum. In the 100 ms ``Scheduled`` run, find the collision
and two individual polls. The monitor sees nine valid frames. An
empty event slot can simply mean neither door has an update.

To see where the poll order and the publisher are specified, inspect
:doc:`the network description </design-guide/ch-descriptions>`. To
decode the switch value itself, start with
:doc:`the signal layout </design-guide/ch-signals>`.

Would you want an urgent brake command to wait for a master to ask
for it? In :doc:`ch-can` a controller can start on its own. The
interesting case is when two controllers start together.
