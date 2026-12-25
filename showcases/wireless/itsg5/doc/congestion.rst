Decentralized congestion control
================================

Did the channel lose the packets, or did the sender discard them
before transmission? Compare the sender's expiry counter with the
receiver's delivery count.

Replay the same burst at an ITS-G5 interface with local decentralized
congestion control (DCC) enabled and disabled. The sender offers 40
broadcast packets of 1,200 bytes at 4 ms intervals starting at 120 ms.
The receiver sits 60 m away. ``ItsG5ReplayEndpoint`` submits packets
directly to the access layer.
``ItsG5Dcc`` tells the MAC when it can transmit. Packets waiting in the
queue may reach their lifetime limit. The receiving endpoint counts
deliveries. No application changes the offered traffic in this experiment.

.. figure:: figures/load-topology.png
   :align: center
   :alt: Qtenv canvas showing the shared radio medium above the sending and receiving vehicles.

   The two-station replay topology in Qtenv.

.. code-block:: sh

   for run in 0 1 2 3 4 5; do
       rodas --release -u Cmdenv -c Load -r "$run" \
           --cmdenv-express-mode=false --cmdenv-log-level=info \
           > "load-$run.log"
   done

Runs 0–2 enable local DCC at the sender. Runs 3–5 disable it. Pair runs
0 and 3, 1 and 4, and 2 and 5 to match seed sets across the 2.2 s runs.
The log lines beginning with ``ITS-G5 offered`` record the packet ID,
submission time, destination, class, and length. Within each pair, the
40 records match.

.. list-table:: Results per run, identical across the three seed pairs
   :header-rows: 1

   * - Metric
     - DCC enabled
     - DCC disabled
   * - Packets delivered
     - 23
     - 40
   * - Sender airtime (ms)
     - 39.008
     - 67.840
   * - Sender deferral events
     - 39
     - 0
   * - Packets expired in the sender's MAC queue
     - 17
     - 0
   * - Peak receiver channel busy ratio
     - 6.784%
     - 33.920%
   * - Mean delay of delivered packets (ms)
     - 390.396
     - 1.696

All 40 packets are accounted for. With DCC, **23 arrive and 17 expire
at the sender**. One packet can be deferred more than once. The 39
deferrals count decisions, and the mean delay covers only deliveries.

DCC spaces out the transmissions to enforce the airtime budget and
minimum off-time. Here that reduces channel occupancy and delays queued
packets long enough for some to expire. The receiver's peak channel
busy ratio is the maximum of the measurements over 100 ms windows. The
sender's measured busy ratio stays at zero because profile 1 measures
received energy and the receiver sends no traffic.

.. figure:: media/channel-busy-ratio.png
   :align: center
   :alt: DCC spreads the burst over a longer interval and lowers the peak receiver channel busy ratio from about 34 percent to about 7 percent.

   The busy-ratio trace for the matched seed set 0 pair.

Open :download:`ItsG5Congestion.anf <../ItsG5Congestion.anf>` in the
OMNeT++ IDE to compare the two busy-ratio traces at seed set 0. The chart
shows each 100 ms measurement at its report time and holds it until the
next report. Export the chart as an image or query the scalar results
for the per-run counts, airtime and delay.

.. code-block:: sh

   opp_charttool imageexport ItsG5Congestion.anf -p "/inet=$INET_ROOT" \
       -f png -d results -o channel-busy-ratio
   opp_scavetool query -l -T s \
       -f 'module =~ "**.endpoint" OR (module =~ "**.sender.wlan.mac.hcf" AND name =~ "packetDropLifetimeExpired:count")' \
       results/Load-*.sca

In the :doc:`live road runs <profiles>`, GeoNetworking also exchanges
congestion information in single-hop broadcasts and computes a global
channel busy ratio. Inspect ``globalChannelBusyRatio:vector`` under each
station's ``router`` to follow that estimate.

What if the source can slow down?
---------------------------------

``CamCongestionFeedback`` uses a moving source and a background transmitter.
Here ``CamService`` can use the busy ratio reported by ``ItsG5Dcc`` to wait
longer before generating another CAM. Compare the sender's generation
and transmission counts for seed set 0 over 25 s.

.. code-block:: sh

   for run in $(seq 0 19); do
       rodas --release -u Cmdenv -c CamCongestionFeedback -r "$run"
   done
   opp_scavetool query -l -T s -f 'module =~ "**.vehicle.cam" AND name =~ "cam*:count"' \
       results/CamCongestionFeedback-*profile=1-#0.sca
   python3 doc/plot_summary_feedback.py results results/cam-feedback.png

Profile 1 generates 240 CAMs and transmits 189 with feedback off. With
feedback on, it generates and transmits 155. The smaller gap comes from
creating fewer messages. These are different offered loads, so use
``Load`` above to study admission with identical inputs.

.. figure:: summary-figures/cam-congestion-feedback.png
   :alt: Mean transmissions decrease from 189 to 155 in profile 1 and from 176.8 to 153 in profile 2.

   Compare the two panels for the same profile and feedback setting.
   Each point is one 25 s run. The line marks the mean of seed sets 0–4.

The two counts agree for every profile 1 run. In profile 2 without
feedback, the sender transmitted 176 or 177 CAMs and the receiver
decoded 173 to 177. With feedback, all five runs transmitted 153 and
the receiver decoded 152 or 153. Fewer missing updates between
generation and transmission can coexist with a lower update rate at
the receiver.
