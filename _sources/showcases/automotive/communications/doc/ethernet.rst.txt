Can a schedule make every command late?
========================================

Yes. In phase 4 the same 13 wheel samples reach the actuator exactly
once in all three configurations. Giving the queue a reserved window
adds waiting time when a sample arrives just after that window closes.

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

The two schedules open the wheel queue for the last 100 µs of each
cycle. In ``Scheduled`` sample 1 waits for the opening at 25.9 ms.
In ``LateWindow`` the opening moves to 27.4 ms. Samples repeat every
10 ms, so they encounter the same point in both cycles. A different
period could change which samples miss the deadline.

To reproduce the plot, run phase 4 from the repository root and pass its
result directory to the plotting script in the OMNeT++ Python environment.

.. code-block:: bash

   python3 examples/automotive/check_communications.py --phase 4
   python3 showcases/automotive/communications/plot.py "$RESULTS" out/deadlines.svg

Set ``RESULTS`` to the directory printed by the first command before
running the second.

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
