How fresh is a sample when FlexRay delivers it?
===============================================

A brake controller needs a recent measurement when it makes a decision.
Even with a working network, the application must write its sample in time
for the controller to select it for a slot. A write just after that selection
waits for a later cycle.

Use the :doc:`stock INET release build </README>` and the
:doc:`FlexRay lab setup </showcases/flexray/index>`. The timing analysis
uses recorded events. You can run it without Qtenv or live traffic.

This lab varies release time, update rate and channel availability in
separate runs. Moving a release by 3 µs can make its delivery almost
**5 ms later**. Follow the sample through the buffer to understand why.

.. figure:: phase.svg
   :alt: Sample 20 arrives after 36 microseconds when released before slot assembly, or 5033 microseconds when released just after it.

   Follow sequence 20 in the application and buffer event files. Each row
   is a separate run. The arrows show event order, with time in milliseconds.

What to measure
---------------

Follow a numbered sample from ECU 0's ``FlexRayDemoApp`` to ECU 2.
``FlexRayController`` selects a buffered value for transmission. Two active
stars carry it on channels A and B, and the receiving application accepts a
newer sequence while suppressing duplicates. ``FlexRayEventRecorder``
records the application, transmit buffer and incoming wire events
separately, making it possible to distinguish a replaced sample from a
duplicate copy.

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
   The buffer holds the latest value, so each new write replaces
   any sample still waiting for its turn.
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

.. admonition:: Exercise · Calculate the delivery fraction

   In the fast-write runs, what fraction of the 50 generated updates does
   ECU 2 accept during the window? Does this alone tell you the age of
   the most recently accepted value?

   **Ten out of 50 updates, or 20%, are accepted.** The fraction counts
   updates, while age measures time since generation of the newest accepted
   one. The figure shows why the accepted value can still be recent even
   when intermediate updates are replaced.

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
