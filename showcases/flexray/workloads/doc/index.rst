How fresh is a sample when FlexRay delivers it?
===============================================

Move a sample's release time by 3 µs and it can arrive almost **5 ms
later**. The controller chooses the contents of a slot before it starts
transmitting. A write just after that decision must wait a cycle.

.. figure:: phase.svg
   :alt: Sample 20 arrives after 36 microseconds when released before slot assembly, or 5033 microseconds when released just after it.

   Follow sequence 20 in the application and buffer event files. Each row
   is a separate run. The arrows show event order, with time in milliseconds.

What to measure
---------------

ECU 0's ``FlexRayDemoApp`` writes numbered samples. ``FlexRayController``
selects the value to send. Two active stars carry channels A and B to ECU 2,
where the receiving application accepts a newer sequence and suppresses
duplicates. ``FlexRayEventRecorder`` records the application, transmit
buffer and incoming wire events separately.

Use cycles 20–29, from 100.138 ms up to 150.138 ms. For **latency**,
start the clock when ECU 0 generates a sample and stop when ECU 2 first
accepts it.

For **age of information**, ask how old ECU 2's newest accepted sample
is at each instant. If a sample goes missing, that age keeps growing. A
short latency for the samples that do arrive can hide a long stretch
without fresh data.

Five comparisons
----------------

1. **Write just before or after slot 3.** In ``PhaseBefore`` the sample
   arrives 1 µs before assembly. In ``PhaseAfter`` it arrives 2 µs after.
   Mean latency rises from 0.036 to 5.033 ms and mean age from 2.536 to
   7.533 ms. Nine of ten new samples reach ECU 2 within the window.
   All nine whose 5 ms deadlines fall within it are late.
2. **Use an earlier dynamic slot.** Compare ``EarlierSlotEmpty`` with
   ``EarlierSlotOccupied``. ECU 1 fills slot 86 on A. ECU 0's slot 87
   latency rises from 2.964 to 3.000 ms. The fraction of time ECU 2's
   incoming A link is busy rises from 1.556% to 2.096%.
3. **Write every 1 ms.** In ``FastContinuous`` and ``FastSingleShot``,
   five writes compete for one slot every 5 ms. The buffer replaces 40
   unsent samples. Only ten of the 50 updates reach the application.
4. **Write every 10 ms.** In ``SparseContinuous`` the controller sends
   the previous value again. ECU 2 suppresses five duplicates.
   ``SparseSingleShot`` clears the buffer after each send. The intervening
   static slots carry null frames, which still occupy the wire. Both
   runs deliver five new values and use 1.524% of the incoming A link.
5. **Cut channel A for four cycles.** Compare ``AOnly`` and ``RedundantAB``
   with ``AOnlyFault`` and ``RedundantABFault``. When ``faultLinkA`` opens,
   the single path delivers six of ten updates and mean age rises to
   7.536 ms. The redundant path delivers all ten via B, keeping mean age
   at 2.536 ms. The cost is extra traffic on B.

.. figure:: media/workloads.png
   :alt: Application and wire measurements for the timing, buffer and redundancy experiments.

   Compare delivery and age together. The fast stream loses many updates
   but the sample selected for each transmission is still recent.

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
