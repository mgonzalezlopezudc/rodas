When can a second FlexRay channel keep data flowing?
====================================================

A technician reconnects both cables. ECU 2 starts receiving data
again in one run and stays silent in another. How can the same repair
have two different outcomes?

Every 5 ms, ECU 0 sends the same 16-byte payload in static slot 3 on
both channels. Eight bytes identify the stream and sample. The other
eight carry data. ECU 2 accepts each new sample once, even when it
receives both copies.

Use the :doc:`stock INET release build </README>` and the
:doc:`FlexRay lab setup </showcases/flexray/index>`. The timing analysis
uses recorded events. You can run it without Qtenv or live traffic.

First interrupt one path, then both. Watch two things at ECU 2.
Does the application receive a fresh value? Does the controller still
have enough timing information to participate in the schedule?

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

In ``Reference`` ECU 2 joins the cluster at 40.138 ms. Give it time to
settle, then follow samples generated from 100 ms up to 235 ms.
The sender produces one every 5 ms, giving (235 − 100) / 5 = **27
samples**. The simulation continues to 240 ms so that even the last
sample has its full 5 ms delivery allowance.

A second measure follows the receiver throughout the observation
period. At any instant the **age of information** is the time since
generation of its newest accepted sample. A value delivered after
0.240 ms is already 0.240 ms old. Just before the next regular
delivery it is 5.240 ms old. The mean is halfway between those
values, **2.740 ms**. If an update goes missing, age keeps growing.

* **One interrupted path.** ``ChannelAFault`` disconnects A from 100.130
  to 120.130 ms. ``StarBranchIsolation`` disables branch 2 at star B
  over the same interval. In each case the other path carries all 27
  samples and the mean age stays at 2.740 ms.
* **One corrupt copy.** In ``CorruptedRedundantCopy``, bit 64 of the A
  copy changes. Look for one frame CRC rejection and acceptance of
  sequence 20 on B. The application still receives all 27 samples.

Why does the longer outage prevent recovery?
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Disconnecting both channels also cuts off the frames used for clock
correction. The controller checks for missing corrections at the end
of each **double cycle**, a pair of 5 ms cycles. The
:download:`cluster schedule <../cluster.xml>` sets two limits. One
missed pair makes ECU 2 passive. Four consecutive missed pairs can
halt it. These thresholds belong to this experiment.

.. raw:: html

   <figure class="route-map" aria-label="Two outcomes after reconnecting both channels">
     <p>What does ECU 2 do when the links return?<small>Both outages start at 100.130 ms, just before cycle 20.</small></p>
     <div class="path-label">RecoverableTargetIsolation · both paths down for 20 ms</div>
     <ol aria-label="Short interruption">
       <li class="device controller"><strong>110.138 ms</strong>Passive after one missed pair</li>
       <li class="device star"><strong>120.130 ms</strong>Both paths return</li>
       <li class="device ecu"><strong>120.243 ms</strong>First new sample accepted</li>
       <li class="device controller"><strong>130.138 ms</strong>Active again</li>
     </ol>
     <div class="path-label">FatalTargetIsolation · both paths down for 50 ms</div>
     <ol class="halted" aria-label="Long interruption">
       <li class="device controller"><strong>110.138 ms</strong>Passive after one missed pair</li>
       <li class="device controller"><strong>140.138 ms</strong>Halted after four missed pairs</li>
       <li class="device star"><strong>150.130 ms</strong>Both paths return</li>
       <li class="device controller"><strong>240.000 ms</strong>Still halted at the end of the run</li>
     </ol>
     <p>A passive controller can receive. A halted controller needs more than a working link to resume communication.</p>
   </figure>

After the 20 ms interruption the application waits only
120.243 − 120.130 = **0.113 ms** for data. The controller needs
a valid pair of cycles with synchronization frames from both
coldstarters to return to ``NORMAL_ACTIVE``. That takes
130.138 − 120.130 = **10.008 ms** from reconnection.
Four samples miss their deadlines.

After the 50 ms interruption the controller remains in ``HALT``.
All 27 samples miss their deadlines, including those generated
after reconnection.

.. figure:: media/dependability.png
   :alt: Mean and maximum age rise when both paths fail. ECU 2 recovers from the passive state after the short outage and remains halted after the longer outage.

   The upper plot compares mean and maximum age across six runs.
   In the lower plot, follow the green line back to active. The
   orange line reaches the halted state before the links return.

.. admonition:: Exercise · Count missed deadlines

   The recoverable isolation misses four of the 27 sample deadlines. How
   many meet their deadlines? Would this result tell you how the 50 ms
   isolation behaves?

   **Twenty-three meet their deadlines in the 20 ms isolation run.**
   Subtract four from 27. The longer isolation is a separate run and its
   controller reaches ``HALT``. Restoring the links alone leaves
   all 27 deadlines unmet.

To reproduce the interruptions, start with the configuration in
:download:`omnetpp.ini <../omnetpp.ini>` and find the matching section
in :download:`faults.xml <../faults.xml>`. The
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
