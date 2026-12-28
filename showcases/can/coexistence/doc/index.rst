How background traffic delays a high-priority CAN frame
=======================================================

In the previous lesson we timed a 256-byte diagnostic transfer. Now
increase the record to 1,024 bytes and share the bus with a controller
that sends a brake command every millisecond. How long can a command
wait even when it has the highest priority?

For a rerun, use the :doc:`stock INET release build </README>` and the
:doc:`CAN lab setup </showcases/can/index>`. The counters and captures
can be collected in Cmdenv without a traffic simulation.

Picture a large frame starting just before the brake command becomes
ready. The command can win the next arbitration, but it must first
wait for the frame on the wire to finish. This wait is called
**non-preemptive blocking**. It depends on both the background frame
duration and the command release time.

Compare a quiet bus with two diagnostic transfers and a stream of large
CAN XL frames. ``CanMac`` gives the command priority at arbitration.
``CanPhy`` determines how long each winning frame occupies ``CanBus``.
Look for the largest delay as well as the average.

See the `rodas/showcases/can/coexistence
<https://github.com/mgonzalezlopezudc/rodas/tree/main/showcases/can/coexistence>`__
directory for the complete setup.

How the nodes interact
----------------------

The five ``CanNode`` modules in ``CanCoexistenceShowcase`` share one
``CanBus``. All contend at 500 kbit/s. The data phase can run at
2 Mbit/s for CAN FD or 10 Mbit/s for CAN XL.

- ``safetyEcu`` sends an eight-byte Classical CAN frame (``0x080``)
  every millisecond during the 0.25 s run.
- ``diagTester`` and ``targetEcu`` exchange a 1,024-byte
  :doc:`diagnostic message <../../isotp/doc/index>` on IDs ``0x7E0``
  and ``0x7E8``. Each block contains up to four frames, with at
  least 1 ms between consecutive data frames.
- In ``ControlWithCanXlBulk``, ``bulkEcu`` sends a 2,048-byte
  CAN XL frame (``0x300``) every 3.1 ms.
- ``monitorEcu`` records completed frames in a SocketCAN capture.

.. figure:: media/topology.png
   :align: center
   :width: 85%
   :alt: A control sender shares the bus with diagnostic endpoints, a bulk sender and a monitor.

   Network topology of ``CanCoexistenceShowcase`` in Qtenv.

Results
-------

How can the table show zero lateness on a bus that takes time to send
a frame? Start with ``results/control_alone.pcap``. The first command
is ready at 1 ms. The monitor records it at 1.218 ms. The next
arrives at 2.218 ms, exactly one period later.

We measure **lateness** against that regular arrival schedule. Take
the first reception in each run and add 1 ms for each subsequent
command. Subtract this predicted time from the actual reception time.
Any delay common to all the commands cancels. In
``results/control_canxl_bulk.pcap``, the first arrival is again
1.218 ms. The twentieth would be due 19 ms later.

.. raw:: html

   <figure class="route-map" aria-label="Two intervals for the twentieth control command">
     <p>How late was command 20?<small>Follow identifier 0x080 in the CAN XL run. All times use the simulation clock.</small></p>
     <ol aria-label="Command 20 from release to reception">
       <li class="device ecu"><strong>20.000 ms</strong>The ECU releases the command.</li>
       <li class="device monitor"><strong>20.218 ms</strong>Expected arrival on the regular schedule.</li>
       <li class="device monitor"><strong>22.004 ms</strong>The monitor records the frame.</li>
     </ol>
     <p>From release to reception, 2.004 ms pass. The frame arrives 22.004 − 20.218 = 1.786 ms late.</p>
   </figure>

Read the mean and maximum together. The 99th percentile gives a
delay at the high end of the distribution. About 99% of arrivals
have this much lateness or less.

.. list-table:: Lateness relative to the first arrival of ``0x080`` (249 frames)
   :header-rows: 1

   * - Configuration
     - Background Workload
     - Mean lateness
     - 99th percentile
     - Maximum lateness
   * - ``ControlAlone``
     - None (baseline)
     - 0.0 µs
     - 0.0 µs
     - 0.0 µs
   * - ``ControlWithIsoTpCanFd``
     - 1024 B ISO-TP (CAN FD 64 B @ 2 Mbps)
     - 3.9 µs
     - 225 µs
     - 225 µs
   * - ``ControlWithIsoTpClassical``
     - 1024 B ISO-TP (Classical 8 B @ 500 kbps)
     - 18.6 µs
     - 130 µs
     - 150 µs
   * - ``ControlWithCanXlBulk``
     - 2048 B CAN XL bulk (@ 10 Mbps)
     - 647.4 µs
     - 1786 µs
     - 1786 µs

The FD transfer uses fewer frames. Its mean delay is lower, yet its
largest observed delay is **225 µs**, compared with **150 µs** for
Classical CAN. With CAN XL, a command can arrive **more than one period
late** despite winning the next arbitration. These maxima depend on when
the background traffic starts.

.. figure:: media/coexistence_blocking.png
   :align: center
   :width: 95%
   :alt: The command arrives on schedule on an idle bus. With large CAN XL frames the largest observed extra delay reaches 1,786 microseconds.

   Follow the individual arrival delays in the timeline, then compare the
   mean and maximum for each workload. The peaks show why a low mean alone
   cannot describe the most delayed command.

.. admonition:: Exercise · A delay beyond one period

   By the time the monitor records command 20, how many **later**
   commands has the application already released?

   **Two.** Commands 21 and 22 became ready at 21 and 22 ms.
   The lateness of 1.786 ms exceeds one period. The full interval
   from release to reception exceeds two. Use the latter to count
   releases while the command was in transit.

Run the experiment
------------------

.. code-block:: bash

   cd showcases/can/coexistence
   for c in ControlAlone ControlWithIsoTpClassical ControlWithIsoTpCanFd ControlWithCanXlBulk; do
       rodas --release -u Cmdenv -r 0 -c "$c"
   done
   python3 plot_results.py

Download :download:`omnetpp.ini <../omnetpp.ini>`,
:download:`CanCoexistenceShowcase.ned <../CanCoexistenceShowcase.ned>`,
:download:`plot_results.py <../plot_results.py>`

After a frame reaches a controller, the application may still select which
traffic to use. Continue to :doc:`../../filtering/doc/index`.
