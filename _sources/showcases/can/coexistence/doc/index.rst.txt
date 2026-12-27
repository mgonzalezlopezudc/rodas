How background traffic delays a high-priority CAN frame
=======================================================

The diagnostic record in the previous lesson shares its bus with other
vehicle functions. Suppose a brake command becomes ready while a diagnostic
frame is already transmitting. This experiment releases a control command
every millisecond and measures how background traffic changes its arrival
times at a monitor.

For a rerun, use the :doc:`stock INET release build </README>` and the
:doc:`CAN lab setup </showcases/can/index>`. The counters and captures
can be collected in Cmdenv without a traffic simulation.

Suppose a large background frame starts just before the brake command
becomes ready. The command can win the next arbitration, but it must first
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

Use the first ``0x080`` reception in each capture as the reference. The
next would appear 1 ms later on a perfectly regular arrival schedule, the
third 2 ms later, and so on. The table measures lateness against that
schedule. It includes backlog from earlier commands and excludes any delay
common to the first reception.

.. list-table:: Arrival delay for control frame ``0x080`` (249 frames)
   :header-rows: 1

   * - Configuration
     - Background Workload
     - Mean delay
     - 99th Percentile
     - Maximum delay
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

   Compare the worst CAN XL arrival delay with the 1 ms release interval.
   How much longer is the measured delay than one interval?

   **Compare like units.** The maximum is 1,786 µs, which is 786 µs more
   than 1,000 µs. The next command has already been released by then.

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
