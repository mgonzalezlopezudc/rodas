Polling a CAN sensor and retrying after contention
==================================================

A sensor loses 50 bids for the bus. You switch on **one-shot mode**,
which prevents an automatic retry after a transmission error. How
many more readings will the monitor miss?

To answer that question we need to distinguish three events. The
sensor produces a reading, its controller wins access to the bus,
and the monitor receives a frame. First follow one reading on a
quiet bus. Then add a competitor.

For a rerun, use the :doc:`stock INET release build </README>` and the
:doc:`CAN lab setup </showcases/can/index>`. The counters and captures
can be collected in Cmdenv without a traffic simulation.

A controller can ask for a reading by sending a **Remote Transmission
Request (RTR)**. The request names a frame identifier and the number
of bytes expected in the reply. The sensor responds with a data frame
under that identifier. A periodic sensor can send the same data
without a poll.

See the `rodas/showcases/can/rtroneshot
<https://github.com/mgonzalezlopezudc/rodas/tree/main/showcases/can/rtroneshot>`__
directory for the complete setup.

How the nodes interact
----------------------

Four controllers share a 500 kbit/s Classical CAN bus. In every
100 ms run, ``monitorEcu`` records the frames it receives.

* In ``RtrOnDemandPolling`` the master (``masterEcu``) requests a reading
  with identifier ``0x120`` every 10 ms. The master uses ``rtr = true``
  and the sensor uses ``autoReplyRtr = true``. In ``PeriodicStreaming``
  the sensor sends that reading every 1 ms without waiting for a poll.
* In ``NormalRetryMode`` and ``OneShotMode`` the sensor sends identifier
  ``0x200`` every 1 ms. A higher-priority node (``highPrioEcu``) sends
  ``0x080`` every 2 ms, so the two compete on alternate samples.
  Only ``OneShotMode`` sets ``sensorEcu.can[0].mac.oneShotMode = true``.

.. figure:: media/topology.png
   :align: center
   :width: 85%
   :alt: The master polls a sensor. A third controller can compete for access while a monitor records the result.

   Network topology of ``CanRtrOneShotShowcase`` in Qtenv.

Results
-------

.. list-table:: RTR polling and one-shot arbitration comparison (0.1 s run)
   :header-rows: 1

   * - Configuration
     - Monitor receptions
     - Samples released
     - Sensor MAC sends
     - Sensor bids lost
   * - ``RtrOnDemandPolling``
     - 18 (9 RTR + 9 Data)
     - 9
     - 9
     - 0
   * - ``PeriodicStreaming``
     - 99
     - 100
     - 100
     - 0
   * - ``NormalRetryMode``
     - 149
     - 100
     - 100
     - 50
   * - ``OneShotMode``
     - 149
     - 100
     - 100
     - 50

Why does a request show a length of eight?
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Open ``results/rtr_polling.pcap``. The first line below shows
``Length: 8``, but the RTR frame carries no data. It asks for eight
bytes. Only the second frame carries the reading. The time column
measures seconds from the first captured frame.

.. code-block:: text

   1   0.000000  →  CAN 16 ID: 288 (0x120), Length: 8 (Remote Transmission Request)
   2   0.000224  →  CAN 16 ID: 288 (0x120), Length: 8
   3   0.010000  →  CAN 16 ID: 288 (0x120), Length: 8 (Remote Transmission Request)
   4   0.010224  →  CAN 16 ID: 288 (0x120), Length: 8

.. raw:: html

   <figure class="route-map" aria-label="Timing of the first CAN poll">
     <p>One poll, two frames<small>The monitor records both frames. These times use the simulation clock.</small></p>
     <ol aria-label="First request and response">
       <li class="device controller"><strong>2.000 ms</strong>The master releases the request.</li>
       <li class="device monitor"><strong>2.090 ms</strong>The monitor receives the request.</li>
       <li class="device monitor"><strong>2.314 ms</strong>The monitor receives the data.</li>
     </ol>
     <p>From one capture entry to the next, 224 µs pass. From the master’s release to the monitor’s first reading, 314 µs pass.</p>
   </figure>

The master sends nine polls, starting at 2 ms and ending at 82 ms.
That gives 9 requests + 9 replies = 18 frames. The periodic sensor
starts at 1 ms and sends every millisecond. Its hundredth release
falls at the 100 ms cutoff. The monitor has received 99 readings by
then. The two runs ask for different numbers of readings, so their
frame counts alone cannot measure the cost of polling.

What changes when the sensor loses a bid?
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. figure:: media/rtr_oneshot.png
   :alt: Nine requests and nine replies compared with 99 periodic frames. Both retry modes record 50 lost bids.

   On the left, separate requests from readings. On the right, compare
   the same competing traffic with one-shot mode off and on.

Compare ``results/normal_retry.pcap`` and ``results/one_shot.pcap``.
At 1 ms the two senders compete. The monitor receives ``0x080`` at
1.218 ms and the sensor's ``0x200`` at 1.444 ms in both runs.
The sensor lost arbitration, so its frame was still waiting for its
first successful turn. The same contest recurs every 2 ms.

One-shot mode changes what happens after a **transmission error**.
Neither run injects such an error, so the two traces agree. The
:doc:`fault burst lab <../../errorconfinement/doc/index>` shows how to
recognize a failed transmission.

.. admonition:: Exercise · Account for the monitor count

   The one-shot run reports 149 monitor receptions and 100 sensor MAC
   sends. Can those two numbers be interpreted as 149 sensor readings?

   **Count by identifier.** The higher-priority controller releases
   at 1, 3, …, 99 ms. All 50 of its frames arrive. The sensor accounts
   for the other 149 − 50 = 99 frames. Its last release is again at
   the cutoff. The 50 lost bids cost time, but no additional readings.

Run the experiment
------------------

.. code-block:: bash

   cd showcases/can/rtroneshot
   for c in RtrOnDemandPolling PeriodicStreaming NormalRetryMode OneShotMode; do
       rodas --release -u Cmdenv -r 0 -c "$c"
   done
   python3 plot_results.py

Optionally inspect the first six captured frames with TShark:

.. code-block:: bash

   tshark -r - -c 6 < results/rtr_polling.pcap

Download :download:`omnetpp.ini <../omnetpp.ini>`,
:download:`CanRtrOneShotShowcase.ned <../CanRtrOneShotShowcase.ned>`,
:download:`plot_results.py <../plot_results.py>`

The next group of labs follows a different in-vehicle network. In
:doc:`/showcases/flexray/index`, controllers coordinate recurring transmission
slots and must first establish a shared schedule. Compare that schedule with
the CAN arbitration contests explored here.
