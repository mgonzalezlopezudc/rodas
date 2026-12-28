How fresh is a sample when FlexRay delivers it?
===============================================

At 100.243 ms ECU 2 accepts a sample in each of two runs. In one
run it gets sample 20. In the other it gets sample 19.
The frame arrived on time in both cases. Did the receiver get a
fresh measurement?

Imagine the rear car's brake controller checking its latest sensor
reading. We isolate that exchange in a three-ECU network. ECU 0
produces numbered samples. ECU 2 uses the newest one it has accepted.
Use the :doc:`stock INET release build </README>` and the
:doc:`FlexRay lab setup </showcases/flexray/index>`. These runs need
neither Qtenv nor a traffic simulation.

.. container::
   :name: id1

   .. raw:: html

      <figure class="route-map" aria-label="Which cycle carries sample 20?">
        <p>Which cycle carries sample 20?<small>Read the events in each run in time order. The controller checks its buffer every 5 ms.</small></p>
        <div class="path-label">PhaseBefore · the write beats the check by 1 µs</div>
        <ol aria-label="Early write">
          <li class="device ecu"><strong>100.207 ms</strong>ECU 0 writes sample 20.</li>
          <li class="device controller"><strong>100.208 ms</strong>Slot 3 takes sample 20.</li>
          <li class="device ecu"><strong>100.243 ms</strong>ECU 2 accepts sample 20.</li>
        </ol>
        <div class="path-label">PhaseAfter · the write misses the check by 2 µs</div>
        <ol aria-label="Late write">
          <li class="device controller"><strong>100.208 ms</strong>Slot 3 takes sample 19.</li>
          <li class="device ecu"><strong>100.210 ms</strong>ECU 0 writes sample 20.</li>
          <li class="device ecu"><strong>105.243 ms</strong>ECU 2 accepts sample 20 one cycle later.</li>
        </ol>
        <p>Moving the write by 3 µs moves delivery by 5 ms. Once the controller selects a sample, a new write cannot change that frame.</p>
      </figure>

What to measure
---------------

In these runs the host application (``FlexRayDemoApp``) writes a value
to a buffer. At slot start ``FlexRayController`` selects the value to
transmit. Each channel has its own active star. A stream can use A
alone or both A and B. ECU 2 accepts a newer sample only once.

**Latency follows one sample.** Subtract the time ECU 0 generated it
from the time ECU 2 first accepted it. For sample 20 in ``PhaseBefore``
the latency is 100.243 − 100.207 = **0.036 ms**. In ``PhaseAfter`` it
is 105.243 − 100.210 = **5.033 ms**.

**Age of information follows the receiver.** Stop the clock at
101 ms. In ``PhaseBefore`` the newest sample at ECU 2 is number 20,
generated at 100.207 ms. Its age is **0.793 ms**. In ``PhaseAfter``
ECU 2 still has number 19, generated at 95.210 ms. Its age is
**5.790 ms**. Age keeps increasing until a fresher value arrives.

.. admonition:: Finding the same write in two files

   ``FlexRayEventRecorder`` records sample numbers in
   ``results/PhaseAfter-application-events.tsv`` and buffer versions
   in ``results/PhaseAfter-buffer-events.tsv``. Times are in seconds.
   Match the ``generated`` and ``bufferUpdated`` rows at 0.100210 s.

   The application starts counting at zero. The first buffer write
   creates version one. In this stream **sample 20 is version 21**.
   Find ``snapshotSelected`` for version 21 at 0.105208 s, then
   ``accepted`` for sample 20 at 0.105243 s. Other streams can use
   other buffers, so match the stream, slot and channel before
   comparing numbers.

Five comparisons
----------------

Use cycles 20 through 29. The measurement window opens at
100.138 ms and closes at 150.138 ms. The simulation continues to
240 ms. This difference matters for the last sample.

**1. Move the write across the slot boundary.** In ``PhaseBefore``
all ten samples generated in the window arrive within it. In
``PhaseAfter``, nine arrive and all nine miss their 5 ms deadlines.
Sample 29 is generated at 145.210 ms. Its deadline of 150.210 ms
falls outside the window, so the deadline calculation excludes it.
Its delivery at 150.243 ms is visible in the full log.

In each run the receiver accepts a fresh value every 5 ms. Age starts
at the delivery latency and grows for another 5 ms before the next
update. Its time average is halfway up that rise. Add 2.5 ms to the
latency to get **2.536 ms** before the boundary and **7.533 ms** after
it. This shortcut depends on the regular spacing and constant latency.

**2. Fill the preceding dynamic slot.** In ``EarlierSlotEmpty``
ECU 0's slot 87 sample takes 2.964 ms to reach ECU 2. In
``EarlierSlotOccupied`` ECU 1 sends in slot 86 on A. The latency
rises to 3.000 ms, a difference of **36 µs**. The fraction of time
ECU 2's incoming A link is busy rises from 1.556% to 2.096%.

Why did slot 87 move by 27 µs in the earlier lab?
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The :doc:`scheduling lab <../../scheduling/doc/index>` uses the same
configuration names. There, ECU 0 sends in slot 86 and ECU 1 in slot 87.
Each carries two bytes. Here the roles reverse and the frames carry
16 bytes each. Compare the time reserved for slot 86 in each schedule.

.. raw:: html

   <figure class="bit-chart" aria-label="Slot 87 starts later when slot 86 carries more data">
     <p>When can slot 87 begin?</p>
     <div>Empty slot 86 · either lab</div>
     <div class="bits" style="--cells: 6">
       <span>86</span><span class="key">87</span>
     </div>
     <div>Scheduling lab · 2 bytes in slot 86</div>
     <div class="bits" style="--cells: 6">
       <span>86</span><span>86</span><span>86</span><span>86</span><span class="key">87</span>
     </div>
     <div>Workload lab · 16 bytes in slot 86</div>
     <div class="bits" style="--cells: 6">
       <span>86</span><span>86</span><span>86</span><span>86</span><span>86</span><span class="key">87</span>
     </div>
     <p>Each box is one nominal 9 µs minislot. Green marks only the first minislot of slot 87. The extra wait is three minislots (27 µs) or four (36 µs).</p>
   </figure>

What happens between transmission opportunities?
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**3. Write every 1 ms.** Five writes compete for one slot every
5 ms. Both ``FastContinuous`` and ``FastSingleShot`` keep the latest
value. Each run replaces 40 unsent samples yet achieves the same
2.536 ms mean age as ``PhaseBefore``. That can work for a speed
display. It would lose most of a sequence of distinct commands.

**4. Write every 10 ms.** In ``SparseContinuous`` the controller
sends the previous value again. ECU 2 suppresses five duplicates.
``SparseSingleShot`` clears the buffer after each send. The intervening
static slots carry null frames, which still occupy the wire. Both runs
deliver five new values and use 1.524% of the incoming A link.

**5. Cut channel A for four cycles.** Compare ``AOnly`` and
``RedundantAB`` with ``AOnlyFault`` and ``RedundantABFault``.
When ``faultLinkA`` opens, the single path delivers six of ten updates
and mean age rises to 7.536 ms. The redundant path delivers all ten
via B, keeping mean age at 2.536 ms. The cost is extra traffic on B.

.. figure:: media/workloads.png
   :alt: Application and wire measurements for the timing, buffer and redundancy experiments.

   The upper plot shows mean age at ECU 2. The lower plot shows
   how much time each incoming link is busy. Compare the two fast
   streams with the sparse streams. Similar link use can hide very
   different ages.

.. admonition:: Exercise · Calculate the delivery fraction

   In the fast-write runs, what fraction of the 50 generated updates does
   ECU 2 accept during the window? Does this alone tell you the age of
   the most recently accepted value?

   **Ten out of 50 updates, or 20%, are accepted.** The fraction counts
   updates, while age measures time since generation of the newest accepted
   one. Check the upper panel. The fast streams and ``PhaseBefore``
   have the same mean age even though their delivery fractions
   are 20% and 100%.

Run the configurations
----------------------

Start in ``showcases/flexray/workloads``.

.. code-block:: sh

   for c in PhaseBefore PhaseAfter EarlierSlotEmpty EarlierSlotOccupied \
            FastContinuous FastSingleShot SparseContinuous SparseSingleShot \
            AOnly RedundantAB AOnlyFault RedundantABFault; do
       rodas --release -u Cmdenv -c "$c" -r 0
   done

Analyze and plot with ``python3 ../analyze.py workloads``.

:download:`Simulation configuration <../omnetpp.ini>`

To find the last instant at which a new version can catch the slot,
:doc:`trace the controller's snapshot </developers-guide/ch-flexray>`.
For another example of :term:`age of information`, compare the two
channels in :doc:`../../dependability/doc/index`.

Continue to :doc:`/showcases/mobility/sumo/doc/index` to follow a vehicle on
a road. Those labs couple traffic movement with network events, allowing you
to trace when a received message can first affect a vehicle's motion.
