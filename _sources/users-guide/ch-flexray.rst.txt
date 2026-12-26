.. _ug:cha:flexray:

FlexRay
=======

.. figure:: figures/landscapes/flexray.webp
   :alt: Two rows of pulses along a car echo the evenly spaced bridge piers
         below, illustrating scheduled slots on two FlexRay channels.
   :align: center
   :width: 100%

A brake controller produces a sample every 5 ms. It has a slot of its
own, and no other controller can take it. Even so, a fresh sample can
sit in the buffer for nearly a full cycle.

The controller chooses what to send at the start of the slot. A sample
that arrives just after that decision has to wait. To work out how long,
find the slot in the shared FlexRay schedule. Each electronic control
unit in the group (the **cluster**) follows that schedule using its own
clock.

.. _ug:sec:flexray:theory:

Read one communication cycle
----------------------------

The schedule repeats. The cycle counter lets a controller distinguish
a slot used every cycle from one used, for example, every eighth cycle.
Follow the two rows in the diagram from left to right.

.. figure:: figures/flexray_cycle_timing.png
   :align: center
   :width: 100%
   :alt: Each cycle has a fixed segment, a dynamic segment, a symbol window and network idle time.

   Compare channels A and B. Fixed slots stay aligned. During the
   dynamic segment a longer transmission on one channel can move its
   next slot later than the corresponding slot on the other channel.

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

What is on the wire?
~~~~~~~~~~~~~~~~~~~~

A five-byte header identifies the slot, payload length in 16-bit words,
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

.. figure:: figures/flexray_topologies.png
   :align: center
   :width: 100%
   :alt: Nodes can connect directly to a shared wire or through branches of an active star. Two channels can use different topologies.

   Follow A and B separately. A failure on one branch need not interrupt
   the other channel. Both still depend on the sending controller.

How do independent clocks agree?
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A **microtick** is a local oscillator tick, nominally 25 ns in this
model. Four ticks make a 100 ns bit at 10 Mbit/s. A **macrotick** is a
schedule unit made of many microticks. Controllers adjust how many local
ticks make up a schedule interval to stay aligned.

Designated synchronization nodes send frames in reserved **key slots**.
Each receiver compares actual and expected arrival times. Differences
within a cycle indicate a clock offset. Changes between even and odd
cycles help estimate a rate error. The fault-tolerant midpoint (FTM)
calculation limits the effect of extreme measurements.

.. figure:: figures/flexray_clock_sync_ftm.png
   :align: center
   :width: 100%
   :alt: The clock algorithm sorts deviations, trims extreme values and takes the midpoint of the remaining range.

   Sort the timing differences and set aside the same number of
   extreme values at each end. The midpoint between the two remaining
   extremes gives a correction estimate.

For example, sort four deviations measured in microticks,
``−12, −2, +4, +18``. With four observations the algorithm drops one
value at each end. The midpoint of −2 and +4 is +1 microtick. Changing
+18 to +500 would give the same result. With only two observations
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

.. figure:: figures/flexray_ttd_startup.png
   :align: center
   :width: 100%
   :alt: Two controllers establish cycle timing from startup frames. Another controller listens before joining.

   First wake the bus drivers. Then follow the two startup controllers
   until their schedules agree. The third node must check that timing
   before it enters ``NORMAL_ACTIVE``.

.. _ug:sec:flexray:overview:

FlexRay Modeling in RODAS
-------------------------

Start with the three-node cluster in ``examples/flexray``. Trace the
host's write through the controller to one or two physical channels.

- :ned:`FlexRayNode`: a FlexRay ECU combining an :ned:`OscillatorBasedClock`
  (25 ns nominal microtick), an optional host application implementing
  :ned:`IFlexRayHost`, and a :ned:`FlexRayInterface`.
- :ned:`FlexRayInterface`: contains one :ned:`FlexRayController` and up to two
  channel-level :ned:`FlexRayPhy` modules (:gate:`channelA` and
  :gate:`channelB`).
- :ned:`FlexRayClusterConfiguration`: parses and validates the shared XML
  cluster schedule and per-node transmit buffer assignments at initialization.
- :ned:`FlexRayWire`: 10 Mbit/s wired channel supplying propagation delay.
- :ned:`WireJunction` and :ned:`FlexRayActiveStar`: physical interconnects for
  passive bus taps and active star couplers, respectively.
- :ned:`FlexRayFaultLink`: scriptable 2-port link fault injector for omission
  and single-bit frame corruption experiments.
- :ned:`FlexRayDemoApp` and :ned:`FlexRayEventRecorder`: configurable host
  traffic generator/sink and structured TSV/JSON event recorder.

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

The default ``cycleOffset`` is zero, so this assignment covers cycles
0, 8, 16 and so on through 56 before the counter wraps. This schedule repeats every 64 cycles. The allowed
repetitions are 1, 2, 4, 5, 8, 10, 16, 20, 32, 40, 50 and 64.
Choose an offset from zero through one less than the repetition.
In ``continuous`` mode a buffer retains its value for the next turn.
In ``singleShot`` mode it clears after transmission.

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

In the :doc:`workload study </showcases/flexray/workloads/doc/index>`,
follow a sequence number through generation, buffer selection and
acceptance. To see the same schedule at work in a gateway, continue
to :doc:`ch-automotive-platform`.
