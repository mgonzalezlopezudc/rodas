Which CAN frame goes first?
===========================

A brake command and a powertrain update become ready on the same wire at
1 ms. Which can use it first, and how long does the other wait? In this
experiment four electronic control units (ECUs) release frames together.
The identifier attached to each frame determines the winner, and the other
controllers continue to compete when the bus becomes available again.

For a rerun, use the :doc:`stock INET release build </README>` and the
:doc:`CAN lab setup </showcases/can/index>`. The counters and captures
can be collected in Cmdenv without a traffic simulation.

Trace one simultaneous release through the model. Each ``CanApp`` supplies a
frame, and ``CanMac`` offers it through ``CanPhy``. The shared ``CanBus``
compares identifiers from the most significant bit. A dominant zero
overrides a recessive one, so the smallest of these equal-length identifiers
wins. Losing controllers wait and compete again. A separate single-sender
experiment measures useful payload delivered per second.

See the `rodas/showcases/can/arbitration
<https://github.com/mgonzalezlopezudc/rodas/tree/main/showcases/can/arbitration>`__
directory for the complete setup.

How the nodes interact
----------------------

Four transmitters and one listener share a ``CanBus``. The brake
controller uses identifier ``0x080``, the powertrain ``0x100``, the body
controller ``0x200`` and the telemetry sender ``0x300``. The listener,
``monitorEcu``, accepts every identifier.

The transmitting controllers use ``acceptanceFilter = "0x7FF/0x7FF"``.
None of the four identifiers matches that rule. A controller can
acknowledge a valid frame on the wire and still keep it out of its
application. This leaves the monitor as the place to count deliveries.

All nodes use ``stuffingMode = "exact"``. The physical layer calculates
the extra bits required by each frame's bit pattern. Arbitration runs
at 500 kbit/s. CAN FD can switch to 2 Mbit/s for data, and CAN XL uses
10 Mbit/s for data.

.. figure:: media/topology.png
   :align: center
   :width: 85%
   :alt: Four sending controllers and a monitor connect to a common CAN bus.

   Network topology of ``CanArbitrationShowcase`` in Qtenv.

The five :download:`configurations <../omnetpp.ini>` each last 200 ms.
In ``PriorityArbitration`` all four senders release their first eight-byte
Classical CAN frames at 1 ms. The brake and powertrain controllers then
send every 2 ms, the body controller every 1 ms and the telemetry sender
every 0.5 ms.

In the other four runs only the brake controller generates traffic.
The intervals between releases are 0.25 ms for Classical CAN, 1.25 ms
for CAN FD without bit rate switching, 0.40 ms for CAN FD with switching
and 2 ms for CAN XL.

Results
-------

Priority Arbitration under Contention
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Read the first two rows together. Every 2 ms the powertrain frame competes
with a brake frame and waits 226 µs before transmission. Follow ``queueingTime`` until the controller takes the
packet from the queue. Compare its 100 sends with the 100 lost bids
recorded by ``canArbitrationLost``. Each release here leads to one
lost contest and one transmission.

.. list-table:: Access to the shared bus in 200 ms at 500 kbit/s
   :header-rows: 1

   * - ECU
     - CAN ID
     - Send Interval
     - Frames Sent
     - Arbitration Losses
     - Mean / Max Queueing Delay
   * - ``brakeEcu``
     - ``0x080``
     - 2.0 ms
     - 100
     - 0
     - 0 µs / 0 µs
   * - ``powertrainEcu``
     - ``0x100``
     - 2.0 ms
     - 100
     - 100
     - 226 µs / 226 µs
   * - ``bodyEcu``
     - ``0x200``
     - 1.0 ms
     - 199
     - 200
     - 292 µs / 452 µs
   * - ``telemetryEcu``
     - ``0x300``
     - 0.5 ms
     - 398
     - 399
     - 381 µs / 678 µs

The lowest-priority controller, ``telemetryEcu``, sends most often and
waits longest. The four MAC send counts sum to 797. The monitor records
796 completed frames (6,368 payload bytes) by the 200 ms cutoff. A send
and its reception can fall on opposite sides of the cutoff.

.. figure:: media/arbitration_priority.png
   :align: center
   :width: 95%
   :alt: The brake controller wins every time it competes. The other senders record lost bids and queueing delays.

   Read the panels together. The left compares frames sent with lost bids.
   The right shows mean and maximum queueing delays. One frame can contribute
   to both counts in the left panel.

How much payload reaches the monitor?
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The next four runs use one sender to compare useful payload delivery.
**Goodput** counts payload bits received at ``monitorEcu.app[0]`` divided
by the 0.199 s from first release to the end of the run. For Classical
CAN, 6,368 × 8 / 0.199 gives 256,000 bit/s. Bit rate switching (BRS)
allows CAN FD to send the data portion faster while arbitration remains
at 500 kbit/s.

The CAN XL run delivers 31.8 times as many payload bits per second as
the Classical run. The payload size, data rate **and send interval** all
change. Use that ratio to compare the configured workloads. To isolate
one setting, hold the others fixed.

.. list-table:: Payload goodput across CAN protocol generations (0.199 s active window)
   :header-rows: 1

   * - Configuration
     - Format & Data Rate
     - Payload
     - Frames Received
     - Payload Received
     - Achieved Goodput
     - Speedup
   * - ``FormatClassical``
     - Classical, 500 kbit/s
     - 8 B
     - 796
     - 6,368 B
     - 256.0 kbps
     - 1.0×
   * - ``FormatCanFdNoBrs``
     - FD, 500 kbit/s
     - 64 B
     - 159
     - 10,176 B
     - 409.1 kbps
     - 1.6×
   * - ``FormatCanFdBrs``
     - FD, 2 Mbit/s data
     - 64 B
     - 497
     - 31,808 B
     - 1.279 Mbps
     - 5.0×
   * - ``FormatCanXl``
     - XL, 10 Mbit/s data
     - 2048 B
     - 99
     - 202,752 B
     - 8.151 Mbps
     - 31.8×

.. figure:: media/format_throughput.png
   :align: center
   :width: 95%
   :alt: Measured payload rate rises from 256 kbit/s in the Classical run to 8.151 Mbit/s in the XL run with a larger payload.

   Compare the payload goodput in the left panel with the ratio to the
   Classical workload in the right panel. The offered workloads differ in
   payload size and interval as well as frame format.

.. admonition:: Exercise · Two frames ahead

   The body controller's maximum queueing delay is 452 µs. How does that
   compare with two waits of 226 µs? What does the comparison suggest?

   **Count the opportunities.** Two intervals of 226 µs total 452 µs.
   This is consistent with the body frame waiting through two such frames.
   The maximum alone does not identify which frames caused a particular wait.

Run the experiment
------------------

Run all five configurations and regenerate the figures from the recorded
``.sca`` and ``.vec`` files.

.. code-block:: bash

   cd showcases/can/arbitration
   for c in PriorityArbitration FormatClassical FormatCanFdNoBrs FormatCanFdBrs FormatCanXl; do
       rodas --release -u Cmdenv -r 0 -c "$c"
   done
   python3 plot_results.py

Download :download:`omnetpp.ini <../omnetpp.ini>`,
:download:`CanArbitrationShowcase.ned <../CanArbitrationShowcase.ned>`,
:download:`plot_results.py <../plot_results.py>`

A frame can wait for its turn even on a healthy bus. Continue to
:doc:`../../errorconfinement/doc/index` to see how controllers respond when
transmission attempts fail repeatedly.
