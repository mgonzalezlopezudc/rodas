When can a second FlexRay channel keep data flowing?
====================================================

A second channel offers another path for a sample. How much does that
help when a link fails? Every 5 ms in this experiment ECU 0 sends the
same numbered 16-byte value in static slot 3 on both channels. ECU 2
accepts a new value once, even when both copies arrive.

Use the :doc:`stock INET release build </README>` and the
:doc:`FlexRay lab setup </showcases/flexray/index>`. The timing analysis
uses recorded events. You can run it without Qtenv or live traffic.

First interrupt one path, then both. Compare accepted samples and controller
state. Restoring the wires after 20 ms lets ECU 2 accept data almost
immediately. After a 50 ms outage it remains silent for the rest of the run.
The synchronization history explains why the two outcomes differ.

How the two paths work
----------------------

Each channel has a separate ``FlexRayActiveStar``. On ECU 2's branches,
``FlexRayFaultLink`` can interrupt a link or flip a bit. The two paths have
the same 75 ns branch delay and 100 ns star forwarding delay.
``FlexRayController`` checks each copy's frame checksum (CRC). The receiving
``FlexRayDemoApp`` uses ``latestValue`` to accept a sequence once.
``FlexRayEventRecorder`` records application events. Compare them with
``node[2].flexray.controller.controllerState``.

What survives a fault?
----------------------

Start with ``Reference``. ECU 2 joins at 40.138 ms. Cycle 20 starts at
100.138 ms. The analysis follows 27 samples generated from 100 ms up to
235 ms, with a 5 ms deadline and observation through 240 ms. The mean
**age of information**, the elapsed time since generation of the newest
accepted sample, is 2.740 ms. Between accepted samples that age grows.
A new sample reduces it to the time already spent in delivery, so an
outage can increase age even before a deadline count is examined.

* **One interrupted path.** ``ChannelAFault`` disconnects A from 100.130
  to 120.130 ms. ``StarBranchIsolation`` disables branch 2 at star B
  over the same interval. In each case the other path carries all 27
  samples and the mean age stays at 2.740 ms.
* **One corrupt copy.** In ``CorruptedRedundantCopy``, bit 64 of the A
  copy changes. Look for one frame CRC rejection and acceptance of
  sequence 20 on B. The application still receives all 27 samples.
* **Both paths down for 20 ms.** In ``RecoverableTargetIsolation``,
  ECU 2 loses synchronization and enters ``NORMAL_PASSIVE`` at 110.138 ms.
  It can receive in this state. After reconnection at 120.130 ms it
  accepts data after **0.113 ms** and returns to ``NORMAL_ACTIVE`` after
  **10.008 ms**. Four samples miss their deadlines.
* **Both paths down for 50 ms.** In ``FatalTargetIsolation``, ECU 2
  enters ``HALT`` at 140.138 ms. The links return at 150.130 ms, but the
  controller stays halted through the end of the run. All 27 samples
  miss their deadlines.

.. figure:: media/dependability.png
   :alt: ECU 2 state changes and delivery results for single and dual channel faults.

   Compare the two periods of isolation. Missing clock corrections can
   keep the controller out of service after the fault ends.

.. admonition:: Exercise · Count missed deadlines

   The recoverable isolation misses four of the 27 sample deadlines. How
   many meet their deadlines? Would this result tell you how the 50 ms
   isolation behaves?

   **Twenty-three meet their deadlines in the 20 ms isolation run.**
   Subtract four from 27. The longer isolation is a separate run and its
   controller reaches ``HALT``, so inspect its own outcome in the list.

These transition times depend on the clock correction limits in
:download:`omnetpp.ini <../omnetpp.ini>`. The
:download:`analysis settings <../experiment.json>` specify the observation
interval and the fault windows.

Run the configurations
----------------------

Start in ``showcases/flexray/dependability``.

.. code-block:: sh

   rodas --release -u Cmdenv -c Reference -r 0
   rodas --release -u Cmdenv -c ChannelAFault -r 0
   rodas --release -u Cmdenv -c RecoverableTargetIsolation -r 0
   rodas --release -u Cmdenv -c FatalTargetIsolation -r 0
   rodas --release -u Cmdenv -c CorruptedRedundantCopy -r 0
   rodas --release -u Cmdenv -c StarBranchIsolation -r 0

Analyze and plot with ``python3 ../analyze.py dependability``.

:download:`Simulation configuration <../omnetpp.ini>`

Continue to :doc:`../../workloads/doc/index` to compare path redundancy
with the effects of buffer updates and sample release timing.
