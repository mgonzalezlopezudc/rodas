How a CAN controller isolates a faulty transmitter
==================================================

A controller that repeatedly disrupts a shared bus can interfere with a
brake command as well as ordinary updates. CAN tracks errors at each
controller and changes its behavior when the error count crosses a
threshold. Follow a faulty sender through two runs and check which frames
a separate observer receives while that sender recovers.

For a rerun, use the :doc:`stock INET release build </README>` and the
:doc:`CAN lab setup </showcases/can/index>`. The counters and captures
can be collected in Cmdenv without a traffic simulation.

The faulty node's physical layer (``CanPhy``) injects errors on selected
attempts. Its controller (``CanMac``) maintains a transmit error counter
(``TEC``), while each receiver maintains a receive error counter (``REC``). Track
the counters separately because a given error affects the sender and
receivers differently.

The first 16 injected errors move the sender from **error active** to
**error passive**. It can still send, but its error flag no longer drives
the bus dominant. Another 16 errors take it **bus-off**, where it stops
participating. Compare the time needed to return from each state.
The rules modeled here are described in ISO 11898-1:2024, clauses
6.6.7.5 and 8.1.4.2–8.1.4.4.

See the `rodas/showcases/can/errorconfinement
<https://github.com/mgonzalezlopezudc/rodas/tree/main/showcases/can/errorconfinement>`__
directory for the complete setup.

How the nodes interact
----------------------

Three controllers share a 500 kbit/s ``CanBus``. The faulty sender
transmits identifier ``0x100``. The ``errorFrameSchedule`` parameter
on its ``CanPhy`` selects the attempts that fail. A second sender
(``healthyEcu``) uses ``0x222``. The listener (``observerEcu``) records
all valid frames.

The sender's ``canTec`` and ``canErrorState`` reveal its progression
through the fault. The listener's ``canRec`` measures receive errors at
a different controller. Inspect both, because one event changes these
counters by different amounts in the configured fault sequence.

.. figure:: media/topology.png
   :align: center
   :width: 80%
   :alt: A faulty transmitter, a healthy transmitter and an observer share a CAN bus.

   Network topology of ``CanErrorConfinementShowcase`` in Qtenv.

Both :download:`configurations <../omnetpp.ini>` run for 30 ms.
In ``BusOffIsolationAndRecovery``, the first 32 transmit attempts fail.
Meanwhile the healthy controller sends an eight-byte Classical CAN
frame every 2 ms.

In ``ErrorPassiveRecovery`` the faulty controller releases a 16-byte
CAN FD frame every millisecond and switches to a faster rate for the
data. Only the first 16 attempts fail. Look for the first successful
transmission after the burst.

Results
-------

Bus-Off Isolation and 128 × 11-Bit Recovery
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

In ``BusOffIsolationAndRecovery``, each injected error adds eight to
``faultyEcu``'s transmit error counter and one to each receiver's receive
error counter. The sender's counter determines the state changes below.
The healthy stream provides a separate observation of continued delivery.

- At the 16th error (``TEC = 128``), ``faultyEcu`` transitions from
  **Error Active (0)** to **Error Passive (1)**.
- At the 32nd error (``TEC = 256``), the sender enters **Bus-Off (2)**
  at 6.458 ms. It returns to **Error Active (0)** at 9.498 ms.
- The controller must count 128 runs of 11 recessive bits. On a
  continuously idle 500 kbit/s bus these take 2.816 ms. Here the healthy
  node also uses the bus, and the measured interval is **3.040 ms**.
- The observer receives 28 valid frames during the run, including all
  15 scheduled healthy frames. The healthy sender can still face delays.

Error Passive and Counter Decrement
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

After 16 errors in ``ErrorPassiveRecovery``, the sender is error
passive (``TEC = 128``) and the observer has ``REC = 16``.
Watch what happens at **2.7885 ms**. The first successful CAN FD
transmission takes the sender's counter down to 127. That single
success is enough to return to the error active state.

The next successes reduce the sender's counter one at a time, reaching 99
at 29.1365 ms. The observer also reduces its counter on valid reception
and reaches zero at 16.1345 ms. Compare the two curves using their own
counters and event times, since they began at different values.

.. figure:: media/tec_error_state.png
   :align: center
   :width: 95%
   :alt: The 32-error burst isolates the transmitter for 3.04 ms. After 16 errors, the next successful transmission restores active operation.

   In the upper plot, measure the interval between entering and leaving
   bus-off. In the lower plot, find the first success after the 16th
   error and watch the sender cross the error passive threshold.

.. admonition:: Exercise · Idle recovery

   A bus-off controller must count 128 sequences of 11 recessive bits.
   At 500 kbit/s, how long would those bits take on a continuously idle
   bus, and how does that compare with this run?

   **Calculate the bit time.** One bit takes 2 µs, so 128 × 11 bits take
   2.816 ms. The observed recovery interval is 3.040 ms because the bus
   also carries the healthy node's traffic.

Run the experiment
------------------

Run both configurations and regenerate the error-counter figure.

.. code-block:: bash

   cd showcases/can/errorconfinement
   rodas --release -u Cmdenv -r 0 -c BusOffIsolationAndRecovery
   rodas --release -u Cmdenv -r 0 -c ErrorPassiveRecovery
   python3 plot_results.py

Download :download:`omnetpp.ini <../omnetpp.ini>`,
:download:`CanErrorConfinementShowcase.ned <../CanErrorConfinementShowcase.ned>`,
:download:`plot_results.py <../plot_results.py>`

With error handling in view, continue to :doc:`../../isotp/doc/index` to
follow a diagnostic record that needs several CAN frames.
