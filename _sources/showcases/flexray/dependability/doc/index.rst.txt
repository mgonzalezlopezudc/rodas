When can a second FlexRay channel keep data flowing?
====================================================

Reconnect both wires after a 20 ms outage and ECU 2 accepts data almost
immediately. Reconnect them after 50 ms and it stays silent for the rest
of the run. To explain the difference, watch what happens to the
controller's clock while the wires are down.

ECU 0 sends the same numbered 16-byte sample on channels A and B in
static slot 3 every 5 ms. Follow the sample to ECU 2, first with one
path broken and then with both.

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
accepted sample, is 2.740 ms.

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
