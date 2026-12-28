Waking a FlexRay Cluster
========================

Before a controller can send a scheduled value, its communication hardware
must be awake. Hardware may sleep to reduce power use. A wakeup pattern
prepares it to participate, while a later startup procedure establishes
the schedule.

Use the :doc:`stock INET release build </README>` and the
:doc:`FlexRay lab setup </showcases/flexray/index>`. The timing analysis
uses recorded events. You can run it without Qtenv or live traffic.

This lab holds startup off for the full 24 ms run. ECU 0 sends the same
pattern over different topologies, making it possible to measure how the
path affects when its neighbors wake. In two runs the sender finishes at
the same time, yet its neighbors wake about 120 µs later through a sleeping
star.

Setup
-----

A **bus driver** is the circuit that sends and receives signals on a
channel. Only ECU 0 starts with its drivers awake. Follow one wakeup
from ECU 0 to a sleeping neighbor.

1. The host application (``FlexRayDemoApp``) selects a channel and
   issues ``WAKEUP``. The controller listens for activity.
2. On a quiet channel, ``FlexRayController`` tells ``FlexRayPhy`` to send
   14 symbols. Each has a 6 µs active phase and an 18 µs idle phase.
   The full pattern nominally lasts 14 × (6 + 18) = 336 µs.
3. A sleeping neighbor reports remote wakeup as soon as it recognizes
   enough of the pattern. Its host enables the corresponding driver.
   This can happen before ECU 0 finishes all 14 symbols.

In the mixed cluster, trace the channels separately. ECU 0 finishes
on B, reconfigures its controller and then requests wakeup on A.

.. figure:: figures/passive-bus.png
   :align: center
   :alt: Qtenv canvas showing three ECUs connected to separate taps on a blue passive bus.

   In ``PassiveWakeup``, the three ECUs attach to the same passive bus on A.

.. figure:: figures/active-star.png
   :align: center
   :alt: Qtenv canvas showing three blue links converging on the channel A star.

   In ``StarWakeup``, each ECU has a separate branch to the sleeping star on A.

.. figure:: figures/mixed-channels.png
   :align: center
   :alt: Qtenv canvas showing the green B star above the ECUs and the blue A bus below them.

   In ``SequentialWakeup``, ECU 0 wakes the peers through the star on B (green),
   then through the passive bus on A (blue).

Results
-------

Measure from pattern start to **peer wakeup**. The initiating node stays
busy sending the pattern even after its peers wake. On the bus, each peer
can listen as soon as the signal arrives. A sleeping ``FlexRayActiveStar``
must first recognize the pattern and wait its configured
70 µs reaction time. It then forwards the remaining symbols, allowing the
downstream drivers to recognize the pattern. In this setup, the
star adds about 120 µs to ECU 1's remote wakeup time. The initiating
controller finishes sending at the same time in the two single-channel runs.

.. figure:: media/wakeup.png
   :align: center
   :alt: Wakeup events relative to pattern start. Both peers wake after about 34 microseconds on the bus and 154 microseconds through the star.

   Each row starts at the first wakeup symbol on its channel. Both peer
   markers shift by about 120 µs when the pattern travels through the star.
   Blue marks A and green marks B.

.. list-table:: Wakeup events in simulation time (ms)
   :header-rows: 1

   * - Configuration and channel
     - Pattern starts
     - ECU 1 wakes
     - ECU 2 wakes
     - Sender returns to READY
   * - ``PassiveWakeup`` A
     - 10.007051
     - 10.041179
     - 10.041304
     - 10.343084
   * - ``StarWakeup`` A
     - 10.007051
     - 10.161316
     - 10.161316
     - 10.343084
   * - ``SequentialWakeup`` B
     - 10.007051
     - 10.161316
     - 10.161316
     - 10.343084
   * - ``SequentialWakeup`` A
     - 20.350135
     - 20.384263
     - 20.384388
     - 20.686169

.. admonition:: Exercise · Compare the paths

   How much later does ECU 1 wake in ``StarWakeup`` than in
   ``PassiveWakeup``? Subtract the two timestamps in the table.

   **The star path is about 120.137 µs later.** The difference is
   10.161316 − 10.041179 = 0.120137 ms. The star first qualifies the
   pattern and reacts, then the downstream ECU qualifies what it receives.
   This comparison does not imply that every star adds the same delay.

Plot delays from each pattern start with ``python3 ../analyze.py wakeup``.
The plot uses ECU 0's transition to wakeup send from ``controllerState``, the
peers' ``remoteWakeupChannel`` events, and ECU 0's
``wakeupCompletedChannel`` events. Channel values 0 and 1 denote A and B.

Run the configurations
----------------------

Run from ``showcases/flexray/wakeup``.

.. code-block:: sh

   rodas --release -u Cmdenv -c PassiveWakeup -r 0
   rodas --release -u Cmdenv -c StarWakeup -r 0
   rodas --release -u Cmdenv -c SequentialWakeup -r 0

:download:`Simulation configuration <../omnetpp.ini>`.

Continue to :doc:`../../startup/doc/index` to see how awake controllers
establish a common communication cycle.
