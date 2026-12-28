.. _ug:cha:flexray:

.. _flexray:

5. Reserving time with FlexRay
==============================

.. figure:: figures/landscapes/flexray.webp
   :alt: Two rows of pulses along a car echo the evenly spaced bridge piers
         below, illustrating scheduled slots on two FlexRay channels.
   :align: center
   :width: 100%

In the CAN trace we could count the bids a controller lost. Suppose
we give the brake controller a turn of its own every 5 ms. No other
controller can take it. Could a fresh sample still wait 4.9 ms?

Imagine the controller checking its transmit buffer at 10 ms and
again at 15 ms. The host, the part of the ECU running the application,
writes a value at 10.1 ms. The transmission opportunity at 10 ms
has already gone. If the value is still in the buffer, the controller
will select it at 15 ms.

FlexRay makes this arrangement possible by giving a group of ECUs,
the **cluster**, a shared schedule. Each ECU follows it using its own
clock. We have traded the problem of resolving simultaneous bids for
two others. The host has to write in time, and the controllers have
to agree on when each turn begins.

.. _ug:sec:flexray:theory:

Read one communication cycle
----------------------------

A **channel** is a physical path that can carry frames. The two
channels, A and B, share a schedule. A **cycle** is one pass
through the schedule. The same slot number recurs on the next pass,
so a controller also keeps a cycle counter. It can use that counter
to reserve a turn every eighth cycle, for example.

.. container:: message-path
   :name: id1

   The four parts of one cycle

   #. **Static segment** The same slots return at fixed intervals.
   #. **Dynamic segment** A busy slot can hold up the next one.
   #. **Symbol window** Time for special signals.
   #. **Idle time** The controllers prepare for the next cycle.

   Both channels enter the same four phases. Within the dynamic segment, a
   busy slot on A can delay the next slot on A while B continues
   independently.

1. The **static segment** reserves equal slots. Each has an owner for
   that channel and cycle. At slot start the controller selects a buffer
   value. The **action point** is the scheduled instant for starting
   transmission within that slot. An empty buffer can produce a null frame.
2. The **dynamic segment** gives unused slots just one short **minislot**.
   A sender with data occupies more minislots. The next identifier then
   starts later on that channel. If it is too late to start, the sender
   must wait for another opportunity.
3. The **symbol window** reserves time for special signaling.
4. **Network idle time** (NIT) leaves a quiet interval before the next
   cycle. The controller can apply an offset correction here.

In the :doc:`two-channel lab </showcases/flexray/scheduling/doc/index>`,
slot 87 begins 2,988.142 µs into cycle 8 on both channels when slot 86
is empty. Give only A a frame in slot 86. Slot 87 now starts at
3,015.139 µs on A, almost 27 µs later. Its start on B stays the same.

What is on the wire?
~~~~~~~~~~~~~~~~~~~~

An oscilloscope shows activity in the brake controller's slot.
Has the application supplied a sample? To answer that, decode the
frame. A five-byte header identifies the slot, payload length in 16-bit words,
cycle and frame flags. An 11-bit header checksum protects selected
fields. A **null frame indicator of zero** means the frame carries no
valid application data. A static null frame still uses time on the wire.

Up to 254 payload bytes follow. A 24-bit frame checksum (CRC) uses a
different initial value for each channel. Two synchronization bits
precede each eight-bit byte, so an encoded byte takes ten bit times.
The number of these bits is independent of the payload values.

One channel or two?
~~~~~~~~~~~~~~~~~~~

A and B can carry separate traffic or two copies of the same sample.
A **passive bus** connects nodes through taps. An **active star** has
one branch per node and forwards signals between branches. Its forwarding
and wakeup delays matter when comparing arrival times.

.. container::
   :name: id2

   .. raw:: html

      <figure class="route-map" aria-label="Two independent paths between the same endpoints">
        <p>Two independent paths between the same endpoints</p>
        <div class="path-label">Channel A</div>
        <ol aria-label="Channel A">
          <li class="device ecu">Sender</li>
          <li class="device star">Active star A</li>
          <li class="device ecu">Receiver</li>
        </ol>
        <div class="branch">Imagine disconnecting the receiver’s branch here.</div>
        <div class="path-label">Channel B</div>
        <ol aria-label="Channel B">
          <li class="device ecu">Sender</li>
          <li class="device star">Active star B</li>
          <li class="device ecu">Receiver</li>
        </ol>
        <div class="branch">The second copy can still reach the receiver on B.</div>
        <p>This example duplicates a sample on two channels. Both paths depend on the same sender. A failure before it creates the sample affects both copies.</p>
      </figure>

How do independent clocks agree?
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A fast clock moves the start of every slot a little earlier.
At 100 parts per million, a clock left uncorrected gains about
0.5 µs per 5 ms cycle. An initial correction alone cannot keep the
controllers aligned.

A **microtick** is a local oscillator tick, nominally 25 ns in this
model. Four ticks make a 100 ns bit at 10 Mbit/s. A **macrotick** is a
schedule unit made of many microticks. Controllers adjust how many local
ticks make up a schedule interval to stay aligned.

Designated synchronization nodes send frames in reserved **key slots**.
Each receiver compares actual and expected arrival times. Differences
within a cycle indicate a clock offset. Changes between even and odd
cycles help estimate a rate error. The fault-tolerant midpoint (FTM)
calculation limits the effect of extreme measurements.

.. container::
   :name: id3

   .. raw:: html

      <figure class="bit-chart" aria-label="Which clock readings determine the correction?">
        <p>Which clock readings determine the correction?</p>
        <div>Four arrival deviations in microticks</div>
        <div class="bits" style="--cells: 4">
          <span class="idle">−12</span><span class="key">−2</span><span class="key">+4</span><span class="idle">+18</span>
        </div>
        <p>Set aside one reading at each end. The midpoint of the two remaining readings is (−2 + 4) / 2 = +1 microtick.</p>
      </figure>

Changing +18 to +500 would give the same result because it would
still be the largest reading. With only two observations
neither extreme is discarded. The model drops one pair for three to
seven values and two pairs for eight or more.

Wakeup and startup are separate
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A sleeping bus driver first needs to recognize a wakeup pattern.
The controller then needs a common cycle before it can exchange
scheduled data. In the time-triggered distributed (TT-D) startup
example, two **coldstarters** can establish that cycle from a quiet
network. They send startup frames with distinct identifiers. A third
controller listens until it can confirm the schedule.

Compare :doc:`wakeup </showcases/flexray/wakeup/doc/index>` with
:doc:`startup </showcases/flexray/startup/doc/index>`. In the first,
the peers wake and no one starts the schedule. In the second,
delaying the third node changes when it receives data.

.. container::
   :name: id4

   .. raw:: html

      <figure class="route-map" aria-label="Two ways to join the schedule">
        <p>Two ways to join the schedule</p>
        <div class="path-label">Start from a quiet network</div>
        <ol aria-label="Start from a quiet network">
          <li>Two coldstarters listen</li>
          <li>One initiates startup</li>
          <li>The other joins</li>
          <li>Both check the timing</li>
        </ol>
        <div class="path-label">Join an active network</div>
        <ol aria-label="Join an active network">
          <li>A third controller listens</li>
          <li>It observes startup frames</li>
          <li>It checks their timing</li>
          <li>It joins the cycle</li>
        </ol>
        <p>Waking a sleeping driver allows it to hear traffic. The controller still needs the checks above before it can take a scheduled turn.</p>
      </figure>

.. _ug:sec:flexray:overview:

FlexRay Modeling in RODAS
-------------------------

Open the three-node cluster in ``examples/flexray``. To trace one
sample, find three decisions in the model.

#. **Who may send?** At initialization :ned:`FlexRayClusterConfiguration`
   reads the shared XML schedule and checks each node's transmit
   buffers. A valid slot assignment gives permission to transmit.
#. **What will it send?** Inside :ned:`FlexRayNode`, the optional host
   implements :ned:`IFlexRayHost`. Here :ned:`FlexRayDemoApp` writes
   samples to a buffer. The node's :ned:`OscillatorBasedClock` supplies
   the local time at which the controller will select a sample.
#. **Where will it go?** Inside :ned:`FlexRayInterface` one
   :ned:`FlexRayController` drives up to two :ned:`FlexRayPhy` modules.
   Follow :gate:`channelA` or :gate:`channelB` onto a 10 Mbit/s
   :ned:`FlexRayWire`. Each wire adds propagation delay.

To see the difference between a missed write and a lost frame, compare
the host and wire events in :ned:`FlexRayEventRecorder`. Later we will
use :ned:`FlexRayFaultLink` to break one of the two paths.

.. _ug:sec:flexray:cycle:
.. _ug:sec:flexray:topologies:

Building Passive Bus and Active Star Clusters in NED
----------------------------------------------------

A single :ned:`FlexRayController` drives both channels when :par:`hasChannelA`
and :par:`hasChannelB` are enabled. Nodes may attach to Channel A only,
Channel B only, or both channels for redundancy.

For an active star, connect each node to a separate branch. The
following excerpt uses the same module names as the example. All
nodes reference one configuration, and the XML must define a matching
entry for each node. A star can start asleep (``initiallyAsleep``). Use
``wakeupReactionTime`` and ``forwardingDelay`` to distinguish waking
the star from forwarding a signal.

.. code-block:: ned

   submodules:
       configuration: FlexRayClusterConfiguration;
       starA: FlexRayActiveStar;
       node[3]: FlexRayNode {
           configurationModule = "^.configuration";
       }
   connections allowunconnected:
       for i=0..2 {
           node[i].channelA <--> FlexRayWire { delay = 75ns; } <--> starA.branch++;
       }

For a **passive bus**, chain :ned:`WireJunction` taps with :ned:`FlexRayWire`
segments instead of using :ned:`FlexRayActiveStar`.

.. _ug:sec:flexray:schedule:

Cluster XML Schedule Configuration and FIBEX Import
---------------------------------------------------

Open ``examples/flexray/passive.xml``. All three controllers use this
file through the :par:`schedule` parameter of :ned:`FlexRayClusterConfiguration`.
Read it from the outside in.

* **Cluster** — The outer ``<cluster>`` sets the cycle length
  (``gMacroPerCycle``), the number and length of static slots
  (``gNumberOfStaticSlots`` and ``gdStaticSlot``), the dynamic segment
  (``gNumberOfMinislots`` and ``gdMinislot``) and the idle time (``gdNIT``).
  This file uses the defaults, including 5,000 macroticks per cycle.
* **Node** — Look at ``node[1]``. It connects to channel A and owns key
  slot 2 (``pKeySlotID``). The node can also specify timing corrections.
  For example, ``pDelayCompensationA`` accounts for delay on channel A.
* **Transmit buffer** — Each ``<transmit>`` assigns one slot on one
  channel. This entry from ``node[1]`` allows a two-byte payload in
  dynamic slot 87 every eighth cycle.

.. code-block:: xml

   <transmit slotId="87" channel="A" cycleRepetition="8"
             payloadWords="1" headerCrc="0x602" mode="continuous"/>

Read this entry as permission to use slot 87 on A in cycles
0, 8, 16 and so on through 56. The default ``cycleOffset`` is zero.
The counter wraps after 64 cycles. For repetitions that do not divide
64, the interval across that wrap need not equal the repetition. To
choose another pattern, set
the repetition to 1, 2, 4, 5, 8, 10, 16, 20, 32, 40, 50 or 64 and
the offset to a value from zero through one less than the repetition.

.. admonition:: Exercise · Which reading survives?

   Suppose the host writes sample 41 in cycle 2 and sample 42 in
   cycle 7 to this same buffer. It makes no other writes through
   cycle 16. Assume the dynamic segment has room. What does the
   receiver see in cycles 8 and 16?

   **Follow the buffer.** Sample 42 replaces 41 before the next
   opportunity. In ``continuous`` mode the buffer retains 42, so the
   receiver can see it twice. In ``singleShot`` mode the controller
   clears the buffer after the first transmission. Two receptions
   need not mean two measurements.

A node with ``channels="AB"`` can send on both channels. Give it two
entries, one with ``channel="A"`` and one with ``channel="B"``.
At initialization, the configuration module rejects assignments that
overlap in channel, slot and cycle. It also checks that each key slot
has one owner and that a static frame fits its slot.

If you already have a FIBEX file, a network description in XML, use
``python/rodas/automotive/fibex.py`` to convert supported schedules.
The converter associates output ports with frames, selects their slots
and cycles and writes the header checksums. See :doc:`ch-automotive-platform`.

.. _ug:sec:flexray:wakeup-startup-sync:

Observing Wakeup, Startup, and Clock Synchronization
----------------------------------------------------

Compare ``cycleStarted`` across nodes with nominal clocks and with
``*.node[1].clock.oscillator.driftRate = 100ppm``. The
:doc:`synchronization study </showcases/flexray/synchronization/doc/index>`
measures the spread for each cycle. If corrections disappear, the
controller can enter ``NORMAL_PASSIVE`` (listening only) or ``HALT``.

.. figure:: figures/flexray_qtenv_startup_controller.png
   :align: center
   :width: 90%
   :alt: Qtenv shows the state, cycle and rate correction of a controller after it joins the cluster.

   In Qtenv, check when the last controller enters ``NORMAL_ACTIVE``.
   Use the cycle counter to match the timing correction with its cycle.

.. _ug:sec:flexray:traffic-faults:

Host Traffic, Fault Injection, and Inspection
---------------------------------------------

For one periodic stream, set the slot and write interval on
:ned:`FlexRayDemoApp`. Here node 0 writes to its slot 3 buffer every
5 ms. Node 1's clock runs 100 parts per million fast.

.. code-block:: ini

   # Excerpt from the three-node setup. The XML assigns slot 3 to node 0.
   *.configuration.schedule = xmldoc("passive.xml")
   *.node[*].host.typename = "FlexRayDemoApp"
   *.node[0].host.coldstarter = true
   *.node[1].host.coldstarter = true
   *.node[0].host.runAt = 12ms
   *.node[1].host.runAt = 13ms
   *.node[2].host.runAt = 13.5ms
   *.node[0].host.staticSlot = 3
   *.node[0].host.staticWriteInterval = 5ms
   *.node[1].clock.oscillator.driftRate = 100ppm

For multiple streams, use the :par:`traffic` and :par:`reception` XML
parameters. Choose ``independent`` to observe the two channels separately.
Choose ``latestValue`` to accept only a newer sample when copies arrive
on A and B.

To see what happens when a link fails, insert :ned:`FlexRayFaultLink` on a
wire segment and schedule ``<set-link-state>`` (omission) or
``<corrupt-next-frame>`` (single-bit flip) events from :ned:`ScenarioManager`.

In Qtenv, open a frame on :ned:`FlexRayWire`. Compare the decoded
:msg:`FlexRayHeader` with the controller state. Check the slot ID and
cycle count first, then the sync, startup and null flags, payload length
and header CRC.

Attach :ned:`AutomotiveBusCanvasVisualizer` with ``busType = "FlexRay"``
to watch slots and cycles on the canvas. For a trace you can analyze
after the run, enable :ned:`FlexRayEventRecorder`. It writes
application, buffer and wire events to TSV files and a JSON manifest.

.. figure:: figures/flexray_qtenv_mixed_slot87.png
   :align: center
   :width: 90%
   :alt: A channel B frame occupies dynamic slot 87. The packet inspector shows its decoded header.

   Open :msg:`FlexRayHeader` for slot 87 on B. Match its cycle and
   frame identifier with the copy on A before comparing their times.

.. _ug:sec:flexray:next:

Follow one sample
-----------------

A host can write a new value before transmission and still miss the
current slot. :doc:`Find the assembly event </developers-guide/ch-flexray>`
and see what that means for a :doc:`gateway </design-guide/ch-gateways>`.

Use the :doc:`workload study </showcases/flexray/workloads/doc/index>`
to follow an application sample through a transmit buffer. The sample
number and buffer version can differ. Match the write time to see
which version carries the sample. Later the
:doc:`brake gateway <ch-automotive-platform>`
will write one copy of a command to such a buffer and send another
over Ethernet. First, what does a reserved opportunity mean on
:doc:`a switched Ethernet link <ch-automotive-ethernet>`?
