How a CAN controller isolates a faulty transmitter
==================================================

The faulty controller fails to send 32 times in a row. The observer
still gets all 15 frames from the healthy controller. To find out how
the two share the bus during the fault, follow ``faultyEcu`` through two
runs.

Its physical layer (``CanPhy``) injects errors on selected attempts. Its
controller (``CanMac``) counts transmit errors (TEC) and each receiver
counts receive errors (REC).

The first 16 injected errors move the sender from **error active** to
**error passive**. It can still send, but its error flag no longer drives
the bus dominant. Another 16 errors take it **bus-off**, where it stops
participating. Compare the time needed to return from each state.
The rules modeled here are described in ISO 11898-1:2024, clauses
6.6.7.5 and 8.1.4.2–8.1.4.4.

See the `rodas/showcases/can/errorconfinement <https://github.com/mgonzalezlopezudc/rodas/tree/main/showcases/can/errorconfinement>`__ directory for the complete setup.

How the nodes interact
----------------------

Three controllers share a 500 kbit/s ``CanBus``. The faulty sender
transmits identifier ``0x100``. The ``errorFrameSchedule`` parameter
on its ``CanPhy`` selects the attempts that fail. A second sender
(``healthyEcu``) uses ``0x222``. The listener (``observerEcu``) records
all valid frames.

Follow ``canTec`` and ``canErrorState`` at the faulty sender. Compare
them with ``canRec`` at the listener to see how the same fault affects
the two controllers differently.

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

In ``BusOffIsolationAndRecovery`` each injected error adds eight to
the transmit error counter (``TEC``) at ``faultyEcu`` and one to
the receive error counter (``REC``) at each receiver.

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

Each subsequent success reduces the sender's counter by one. It
reaches 99 at 29.1365 ms. The observer counts down once per valid
frame received and reaches zero at 16.1345 ms.

.. figure:: media/tec_error_state.png
   :align: center
   :width: 95%
   :alt: The 32-error burst isolates the transmitter for 3.04 ms. After 16 errors, the next successful transmission restores active operation.

   In the upper plot, measure the interval between entering and leaving
   bus-off. In the lower plot, find the first success after the 16th
   error and watch the sender cross the error passive threshold.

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
