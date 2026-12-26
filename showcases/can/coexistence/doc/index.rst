How background traffic delays a high-priority CAN frame
=======================================================

A controller releases a command every millisecond. In the CAN XL run,
one command reaches the monitor 1,786 µs behind schedule. By then the
controller has already released the next one.

A large background frame can start just before a command becomes ready.
The command can win the next arbitration, but the frame on the wire must
finish first. This wait is called **non-preemptive blocking**.

Compare a quiet bus with two diagnostic transfers and a stream of large
CAN XL frames. ``CanMac`` gives the command priority at arbitration.
``CanPhy`` determines how long each winning frame occupies ``CanBus``.
Look for the largest delay as well as the average.

See the `rodas/showcases/can/coexistence <https://github.com/mgonzalezlopezudc/rodas/tree/main/showcases/can/coexistence>`__ directory for the complete setup.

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

Find the first ``0x080`` reception in each capture. Predict the next one
1 ms later, the third 2 ms later, and so on. The table shows how late
each reception was relative to this schedule. A delayed frame can also
hold up a subsequent command. This measure includes that backlog and
excludes any delay common to the first reception.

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

   Per-frame blocking delay timeline and mean/worst-case summary for ``0x080``
   across all four coexistence scenarios.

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
