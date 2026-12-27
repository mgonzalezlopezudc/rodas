Coldstart and Late Integration
==============================

After wakeup, a controller can listen to the channel but still lacks a
shared communication cycle. Startup frames help controllers establish that
cycle. A controller joining later must first determine when it can participate.

Use the :doc:`stock INET release build </README>` and the
:doc:`FlexRay lab setup </showcases/flexray/index>`. The timing analysis
uses recorded events. You can run it without Qtenv or live traffic.

In this lab ECU 2 can hear startup frames and still wait for the full
140 ms run. The experiment keeps the passive bus and two distinct startup
frame IDs fixed, while changing when hosts issue ``RUN``, the command to
begin participation. Follow ECU 2 through its first application delivery
to distinguish reception of a startup frame from joining the schedule.

Setup
-----

Coldstart establishes a shared cycle on a quiet bus. A **coldstarter**
is allowed to initiate that process. Its **key slot** is the reserved
transmission opportunity for its startup frames. In each ``FlexRayNode``,
``FlexRayDemoApp`` issues ``RUN`` and ``FlexRayController`` decides when
the node may join. A double cycle is an even cycle followed by an odd one.

In ``ClusterStartup``, ECU 0 issues ``RUN`` at 12 ms and initiates coldstart.
ECU 1 starts listening at 13 ms and follows the leader. ECU 2 starts
listening at 13.5 ms. The two coldstarters exchange key-slot frames. ECU 2
uses the startup frames to align its local schedule, then checks two
successive double cycles with qualifying startup frames from distinct IDs.
The frame ID identifies the scheduled sender for this check, so a second
frame from the same ID cannot supply the evidence of a distinct sender.

``LateIntegration`` moves only ECU 2's ``RUN`` command to 100 ms. Its bus
driver is already awake, so the existing cluster can keep running while
the controller waits for the host to start it. ``SingleColdstarter`` moves
ECU 1's ``RUN`` beyond the 140 ms observation window. ECU 2 can hear ECU 0's
startup frames in this case, and ECU 0 retries after failing the consistency
check.

.. figure:: ../../wakeup/doc/figures/passive-bus.png
   :align: center
   :alt: Qtenv canvas showing ECU nodes 0, 1, and 2 on one passive bus.

   The three configurations use this Qtenv topology. ECU 0 leads coldstart,
   ECU 1 can follow, and ECU 2 integrates from the startup frames on A.

Results
-------

Read each row from left to right. The first three times mark controller
readiness. Only the last column confirms that the receiving application
got the slot 3 data. A dash means the event never occurred within 140 ms.

With both coldstarters available, ECU 0 and ECU 1 enter normal active at the
same times in the first two runs. When ECU 2 starts late, it enters normal
active about 32.052 ms after its own ``RUN`` and receives slot 3 in that
cycle. With one coldstarter, no controller becomes normal active and ECU 2
receives no slot 3 payload during the run.

.. figure:: media/startup.png
   :align: center
   :alt: Three timelines show host RUN, entry to normal active, and first delivery. Four attempts appear in the single-coldstarter run.

   ECU 2's later ``RUN`` shifts its first delivery to about 132 ms. The two
   coldstarters enter normal active at the same times in both successful runs.

.. list-table:: First normal-active transitions and first application delivery (ms)
   :header-rows: 1

   * - Configuration
     - ECU 0 active
     - ECU 1 active
     - ECU 2 active
     - Slot 3 delivered to ECU 2
   * - ``ClusterStartup``
     - 52.045030
     - 57.045370
     - 62.045875
     - 62.150900
   * - ``LateIntegration``
     - 52.045030
     - 57.045370
     - 132.052150
     - 132.157175
   * - ``SingleColdstarter``
     - —
     - —
     - —
     - —

Plot the timeline with ``python3 ../analyze.py startup``. It uses
``runIssued`` on each host, the first ``controllerState`` sample with value 1
(normal active), and the first ``receivedOnA`` sample with value 3 on ECU 2.
In the single-coldstarter run, the plot also shows each of ECU 0's four
entries to coldstart collision resolution (state 9).

.. admonition:: Exercise · Time from join to delivery

   In ``LateIntegration``, how long after ECU 2 issues ``RUN`` does the
   first slot 3 payload reach its application?

   **The elapsed time is 32.157175 ms.** Subtract the 100 ms command
   time from 132.157175 ms. ECU 2 first becomes active at 132.052150 ms,
   so the application delivery follows about 0.105 ms later. This includes
   the particular late-join timing in this run.

Run the configurations
----------------------

Run from ``showcases/flexray/startup``.

.. code-block:: sh

   rodas --release -u Cmdenv -c ClusterStartup -r 0
   rodas --release -u Cmdenv -c LateIntegration -r 0
   rodas --release -u Cmdenv -c SingleColdstarter -r 0

:download:`Simulation configuration <../omnetpp.ini>`.

Continue to :doc:`../../synchronization/doc/index` to examine how the
joined controllers keep their independently driven schedules aligned.
