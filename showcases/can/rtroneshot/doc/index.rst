Polling a CAN sensor and retrying after contention
==================================================

A vehicle controller can request a sensor reading when it needs one, or
the sensor can publish readings periodically. Both approaches produce bus
traffic. Compare the request and response frames with a periodic stream,
then introduce a competing sender to see how arbitration interacts with
the controller's one-shot setting.

For a rerun, use the :doc:`stock INET release build </README>` and the
:doc:`CAN lab setup </showcases/can/index>`. The counters and captures
can be collected in Cmdenv without a traffic simulation.

First compare two ways to get the reading. The master can send a Remote
Transmission Request (RTR) with a frame identifier and the requested
length. The sensor's ``CanApp`` replies under the same identifier. Or
the sensor can send periodically. Then use the last two runs to see what
happens when a second sender competes for the bus.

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

The monitor counts 18 frames for nine polled readings and 99 frames for
periodic streaming. Each polled reading needs a request and a reply, and the
two configurations request different numbers of readings. The periodic
sender releases sample 100 at the run boundary, too late for the monitor to
receive it. Inspect the alternating request and reply flags in
``results/rtr_polling.pcap``.

.. code-block:: text

   1   0.000000  →  CAN 16 ID: 288 (0x120), Length: 8 (Remote Transmission Request)
   2   0.000224  →  CAN 16 ID: 288 (0x120), Length: 8
   3   0.010000  →  CAN 16 ID: 288 (0x120), Length: 8 (Remote Transmission Request)
   4   0.010224  →  CAN 16 ID: 288 (0x120), Length: 8

.. figure:: media/rtr_oneshot.png
   :alt: Nine requests and nine replies compared with 99 periodic frames. Both retry modes record 50 lost bids.

   The left panel counts completed frames. An RTR frame carries no data,
   so the count alone cannot tell you what fraction of time the bus was busy.

Now compare the final two rows. Both have 50 lost bids and 100 sensor MAC
sends. A lost bid leaves the frame pending and does not trigger the
transmission-error retry behavior controlled by ``CanMac.oneShotMode``.
Neither run injects a transmission fault. See
:doc:`../../errorconfinement/doc/index` for a fault burst.

.. admonition:: Exercise · Account for the monitor count

   The one-shot run reports 149 monitor receptions and 100 sensor MAC
   sends. Can those two numbers be interpreted as 149 sensor readings?

   **Separate the senders.** The monitor also receives the higher-priority
   controller's traffic. Its total combines streams and is measured at
   reception, while the sensor count is measured at the MAC send point.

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
