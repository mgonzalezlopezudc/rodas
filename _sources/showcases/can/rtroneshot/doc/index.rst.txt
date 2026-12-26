Polling a CAN sensor and retrying after contention
==================================================

A sensor loses 50 bids for the bus. Switch on one-shot mode and it still
sends all 100 readings. Losing a bid leaves a frame pending.
``CanMac.oneShotMode`` disables retries after a transmission error, and
neither of the two competing-sender runs injects one.

First compare two ways to get the reading. The master can send a Remote
Transmission Request (RTR) with a frame identifier and the requested
length. The sensor's ``CanApp`` replies under the same identifier. Or
the sensor can send periodically. Then use the last two runs to see what
happens when a second sender competes for the bus.

See the `rodas/showcases/can/rtroneshot <https://github.com/mgonzalezlopezudc/rodas/tree/main/showcases/can/rtroneshot>`__ directory for the complete setup.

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

The monitor counts 18 frames for nine readings and 99 for periodic
streaming. Polling requests fewer samples and needs two frames per
reading. The periodic sender releases its 100th sample at the run
boundary, too late for the monitor to receive it. Inspect the alternating
request and reply flags in ``results/rtr_polling.pcap``.

.. code-block:: text

   1   0.000000  →  CAN 16 ID: 288 (0x120), Length: 8 (Remote Transmission Request)
   2   0.000224  →  CAN 16 ID: 288 (0x120), Length: 8
   3   0.010000  →  CAN 16 ID: 288 (0x120), Length: 8 (Remote Transmission Request)
   4   0.010224  →  CAN 16 ID: 288 (0x120), Length: 8

.. figure:: media/rtr_oneshot.png
   :alt: Nine requests and nine replies compared with 99 periodic frames. Both retry modes record 50 lost bids.

   The left panel counts completed frames. An RTR frame carries no data,
   so the count alone cannot tell you what fraction of time the bus was busy.

Now compare the last two rows. Both have 50 lost bids and 100 sensor
MAC sends. No transmission fault occurs, so the retry limit never comes
into play. See :doc:`../../errorconfinement/doc/index` for a fault burst.

Run the experiment
------------------

.. code-block:: bash

   cd showcases/can/rtroneshot
   for c in RtrOnDemandPolling PeriodicStreaming NormalRetryMode OneShotMode; do
       rodas --release -u Cmdenv -r 0 -c "$c"
   done
   tshark -r - -c 6 < results/rtr_polling.pcap
   python3 plot_results.py

Download :download:`omnetpp.ini <../omnetpp.ini>`,
:download:`CanRtrOneShotShowcase.ned <../CanRtrOneShotShowcase.ned>`,
:download:`plot_results.py <../plot_results.py>`
