When can a slower clock speed up delivery?
==========================================

In the :doc:`wheel experiment <ethernet>` every sample arrived at
the same point in the switch cycle. Now let the switch clock run
slightly slower than the sensor clock. Sample 42 reaches the
actuator **1,143.92 µs** after measurement. Sample 43 needs only
**237.10 µs**. What changed in those ten milliseconds?

Use the :doc:`stock INET release build </README>` for these wired runs.
They have their own comparison script, separate from the five phases
in the :doc:`preceding labs <index>`.

The last few microseconds of a window
-------------------------------------

In ``SyncOutage``, the switch opens the wheel queue for the last
100 µs of each millisecond on its local clock. A separate link carries
time updates. Interrupting that link leaves the wheel, camera and radar
traffic running. At 300 ms the switch clock starts losing 100 µs per
second. Its gate now closes a little later on every cycle.

.. list-table:: Two arrivals with the wheel gate open
   :header-rows: 1

   * - Sample
     - Arrival at queue
     - Until closing
     - Queue wait
   * - 42
     - 435.00677 ms
     - 6.73 µs
     - 906.82 µs
   * - 43
     - 445.00677 ms
     - 7.73 µs
     - 0 µs

.. admonition:: Exercise · Can the frame finish?

   A frame needs 576 bits plus 64 physical-layer bits at 100 Mbit/s.
   The gate also allows for a 960 ns interframe gap. Both samples
   arrive while the gate is open. Which can start immediately?

   **Count the remaining microseconds.** Sending 640 bits takes
   6.40 µs. With the gap, the switch needs 7.36 µs. Sample 42 has
   only 6.73 µs left and waits for another opening. Sample 43 has
   7.73 µs left. It fits with just 0.37 µs to spare.

Over 10 ms the clock loses another microsecond. That is enough to
move the closing instant past the point where a complete frame fits.

The first four late samples, 39 through 42, all arrived **before** the
switch reported a synchronization timeout at 625.01493 ms. The alarm
measures silence from the time source. The actuator checks elapsed time
against a separate 1,140 µs threshold. All 113 samples arrived. All would
have met the 2 ms deadline used in :doc:`ethernet`.

At 875.01493 ms the next complete time update advanced the switch
clock by 57.51 µs. Sample 86, created at 875 ms, had already left the
queue. Sample 87 waited for the next window again. With either continuous
updates or a stable oscillator, no samples exceeded 1,140 µs.

Which transfer leaves more room for braking?
---------------------------------------------

Leave the switch and consider a heavy vehicle using J1939, a
family of protocols for communicating over CAN. A sender can announce
a multi-frame record to all listeners and pace the packets itself,
or arrange a directed transfer in which a receiver grants permission
to send a block. Which leaves more gaps for a brake command?

On a separate 500 kbit/s CAN bus, an electronic control unit starts a
20-byte transfer at 1 ms. Four brake frames follow at 1.1, 2.1, 3.1 and
4.1 ms. Open the two captures in Wireshark. Use ``can.id == 0x100``
to isolate the brakes. Read timestamps as seconds since the start of the
simulation.

.. list-table:: Delays from release to reception
   :header-rows: 1

   * - Transport
     - Record delay
     - Brake delays (µs)
     - Over 350 µs
   * - Brakes alone
     - —
     - 218, 218, 218, 218
     - 0
   * - :download:`Broadcast <media/Bam.pcap>`
     - 151.116 ms
     - 404, 218, 218, 218
     - 1
   * - :download:`Directed <media/Directed.pcap>`
     - 1.862 ms
     - 406, 482, 270, 218
     - 2

The broadcast announcement occupies the bus when brake 1 is released.
The sender then waits 50 ms after each confirmation. All four brakes
arrive before the first data packet.

In the directed capture, frame 3 grants permission for three packets.
Frame 5 is already transmitting when brake 2 becomes ready at 2.1 ms.
The brake has priority at the next arbitration and arrives at 2.582 ms.
Frame 7 completes the record at 2.862 ms. Frame 8 acknowledges it at
3.144 ms. The short transfer puts more traffic into these four milliseconds.
Different release times can change that result.

Reproduce both experiments
--------------------------

From the project root after a release build, run

.. code-block:: bash

   source setenv
   python3 examples/automotive/check_timing_transport.py

The `experiment guide <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/timing-transport.md>`__
lists all eleven configurations and the limits of the IEEE and Linux
references. The captures above come from RODAS. The comparison uses a
separate Linux J1939 socket exchange to check the frame bytes.

Continue to :doc:`the CAN experiments </showcases/can/index>` to
see exactly which bits decide whether a brake frame has to wait.
