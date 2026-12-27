Can a schedule make every command late?
========================================

A wheel sensor takes a sample every 10 ms. The car needs a command
at the actuator within 2 ms of each measurement. A designer gives
that traffic an exclusive transmission window on the Ethernet
switch. Is a 100 µs window long enough?

For phase 4, use the :doc:`stock INET release build </README>`.
The :doc:`lab setup <index>` shows how to select the wired comparison.
You can read the capture without running the simulator.

Look first at the dashed deadline in the plot. Each bar represents
the slowest of 13 commands in one phase 4 run. To explain why the
third bar crosses the line, we need to place the window on the same
time axis as the measurements.

.. figure:: media/deadlines.svg
   :width: 100%
   :alt: Maximum delay increases from 0.326 ms with ordinary queues to 1.130 ms with a 1 ms cycle and 2.630 ms with a 2.5 ms cycle.

   Run 0 of each configuration, from 0 to 150 ms. Each bar shows the
   largest of 13 measured delays. The dashed line marks the 2 ms
   application deadline.

Following one sample
--------------------

The provider creates sample 1 at 25 ms. A SOME/IP notification carries
the sample ID and the original timestamp. At the zone switch, the wheel
queue shares a 100 Mbit/s link with camera and radar traffic. The client
waits 200 µs after accepting a sample before sending the command.

.. list-table:: Measured maxima from the same sampling instant for each command
   :header-rows: 1

   * - Configuration
     - To subscriber
     - To actuator
     - Late / missing
   * - ``Zonal``
     - 108.47 µs
     - 325.90 µs
     - 0 / 0
   * - ``Scheduled``
     - 912.90 µs
     - 1,130.33 µs
     - 0 / 0
   * - ``LateWindow``
     - 2,412.90 µs
     - 2,630.33 µs
     - 13 / 0

.. admonition:: Exercise · When does the next window open?

   Sample 1 is ready at 25 ms. Each schedule reserves the last
   100 µs of a cycle for the wheel queue. The cycle lasts 1 ms in
   ``Scheduled`` and 2.5 ms in ``LateWindow``. When can sample 1
   first leave? Can the actuator still meet the 27 ms deadline?

   **Mark the next cycle end.** The two cycles end at 26 and
   27.5 ms. Subtract 0.1 ms to get openings at 25.9 and 27.4 ms.
   In the second case the deadline has already passed while the
   sample is waiting in the switch.

Why do all 13 samples miss in ``LateWindow``? The 10 ms sampling
period spans exactly four of its cycles. Each sample arrives at
the same point in the schedule. Changing the period could break
that pattern. In all three runs the actuator receives all 13
commands exactly once.

To reproduce the plot, run phase 4 from the repository root and pass its
result directory to the plotting script in the OMNeT++ Python environment.

.. code-block:: bash

   python3 examples/automotive/check_communications.py --phase 4

Set ``RESULTS`` to the directory that command prints, for example
``RESULTS=/path/to/the/printed/directory``, then run:

.. code-block:: bash

   python3 showcases/automotive/communications/plot.py "$RESULTS" out/deadlines.svg

What survives a link failure?
-----------------------------

In a separate experiment, ``Replication`` sends copies over two paths.
Open the :download:`secondary link capture <media/secondary.pcapng>`
and filter on ``vlan.id == 2 && udp.dstport == 30502``. Six frames
cross this link at 10 ms intervals. It fails at 80 ms, before sample 7.

To see what arrived on the other path, compare the backbone merger's
``incomingPacketLengths`` and ``outgoingPacketLengths`` vectors. Each
of the first six sample windows has two 432-bit inputs. The last seven
have one each. Every window has one output. Check ``actuated`` for IDs
1 through 13. The capture alone cannot establish duplicate elimination.

This replication experiment is separate from the IEEE 802.1DG automotive
profile. The :doc:`compatibility notes </COMPATIBILITY>` describe the
selected capabilities and unverified requirements.

To follow the same command across a change of link type, compare
:doc:`the gateway's input and output records </developers-guide/ch-automotive-extensions>`.

A second link can keep a stream alive. Can it help if a receiver
never gives permission to continue? Follow a :doc:`diagnostic read
<diagnostics>` across two networks.
