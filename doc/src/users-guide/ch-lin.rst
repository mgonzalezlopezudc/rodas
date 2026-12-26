.. _ug:cha:lin:

Local Interconnect Network (LIN)
================================

.. figure:: figures/landscapes/lin.webp
   :alt: A passenger presses the window switch. A cutaway of the door shows the
         signal wire linking the switch to the window motor controller.
   :align: center
   :width: 100%

Press the window switch just before the door controller's turn to speak
and it can report the change almost at once. Press it just after that
turn and the same report usually waits a whole round.

On a Local Interconnect Network (LIN), one controller (the **master**)
sets the pace by sending a series of **headers**. Each header asks for a
particular response. Each device knows which requests to answer.

The example uses a single signal wire at 19.2 kbit/s. A group of nodes
on that wire is a **cluster**. RODAS models the schedule, frame timing
and responses. The electrical details below explain the frame design.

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

.. figure:: figures/lin_sync_and_voltage.png
   :align: center
   :width: 100%
   :alt: The sync byte creates alternating signal levels that a receiver can use to measure the duration of a bit.

   Panel A shows the voltage levels. In panel B count the falling
   edges of the sync byte after the break.

How long does a poll take?
~~~~~~~~~~~~~~~~~~~~~~~~~~

The master sends the break with delimiter (14 nominal bits), sync byte
(10 bits) and protected identifier (10 bits). A serial byte on this
wire includes a start and a stop bit. The **publisher**, the node
responsible for this identifier, sends one to eight data bytes and a
checksum. The master can also be the publisher.

.. figure:: figures/lin_topology_and_frame.png
   :align: center
   :width: 100%
   :alt: The master sends a header, a publisher answers and the schedule moves on to the next slot.

   Find the master in A. In B, notice where it finishes the header
   and the publisher starts the response. In C, follow the individual
   polls that resolve two simultaneous responses.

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

      The header ends after 1.771 ms. A named schedule in RODAS
      needs a slot longer than :math:`1.4 \times T_{\text{nominal}}`,
      about 4.67 ms here. A 5 ms slot works if the configured response
      delay also leaves time to finish before the next header.

What happens when two doors change at once?
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Each entry in the schedule reserves a **slot**, the interval until
the next entry. The master can use it in different ways.

* An **unconditional poll** expects a response from one named publisher.
  Silence here means a missing response.
* An **event-triggered poll** asks several publishers whether their data
  changed. Silence is normal. One responder puts its own protected
  identifier in byte zero. If two answer, their responses collide and
  the master runs a short schedule polling them individually.
* A **sporadic slot** lets the master send the first pending update in a
  priority list. With no pending update the slot stays silent.

A sleep command suspends the schedule. A node can wake the cluster with
a dominant pulse. The timing settings below determine when polling resumes.

.. _ug:sec:lin:inet-model:

LIN Modeling in RODAS
---------------------

The two modules are in ``rodas.linklayer.lin``. Open
``examples/automotive/lin`` for a runnable network.

The :ned:`LinBus` module models the shared wire and the master.
It sends each header to every :ned:`LinNode` and checks the response.
If a publisher replies with a valid frame, the bus delivers it to the
nodes and emits ``linFrame``. A missing reply, a bad checksum and
simultaneous replies produce different counters.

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

Use ``*.master.schedule = xmldoc("body.xml")`` for slots of different
lengths. The following table comes from the ``Scheduled`` example.
Follow event ``0x20`` to the ``doors`` schedule when both members reply.
Return to ``normal`` after the two individual polls.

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

Run ``Nominal``, ``Missing``, ``Corrupt`` and ``Scheduled`` in
``examples/automotive/lin``. In the 41 ms nominal run, the master
starts five headers but only four frames finish. The final header
starts at 40 ms. In both fault runs the monitor receives two frames.
Only ``Missing`` counts two absent replies. Only ``Corrupt`` counts
two invalid ones.

In the 100 ms scheduled run look for one ``linCollision`` followed by
two individual polls. The monitor receives nine valid frames. An empty
event slot can also mean that no publisher had an update. For a network
where the senders themselves compete for access, continue to :doc:`ch-can`.
