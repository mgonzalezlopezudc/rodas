Decentralized congestion control
================================

Of 40 packets offered by the sender, the receiver gets 23. Trace the
remaining 17 through the sender’s queue before attributing the difference
to radio loss.

To reproduce the radio timings, use the :doc:`extended INET release build
</COMPATIBILITY>` and the :doc:`ITS-G5 lab setup <index>`. This network
runs in Cmdenv without a live SUMO road.

Several cars may need the channel at once, including a car sending a
brake warning. Decentralized congestion control (DCC) regulates each
station’s channel use to reduce persistent load. Delaying a packet can
also make it too old to send. This experiment separates that queueing
effect from any change in the application’s offered traffic.

Replay the same burst at an ITS-G5 interface with local DCC enabled
and disabled. The sender offers 40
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

Before examining the results, predict where a packet can disappear if
the interface delays it beyond its lifetime. The table separates sender
queue expiry from successful delivery.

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

.. admonition:: Exercise · Account for the burst

   With DCC enabled, 40 packets are offered and 23 are delivered. Where
   are the other 17, and do 39 deferrals mean that 39 packets were lost?

   The sender’s lifetime expiry counter accounts for the **17 packets**
   before transmission. The 39 deferrals count decisions to wait.
   A deferred packet can still arrive. The mean delay covers only
   the 23 packets that reached the receiver.

DCC enforces an airtime budget and a minimum interval off the channel.
The resulting spacing lowers occupancy in this run. It also makes some
packets wait beyond their configured lifetime and expire in the queue.
The receiver’s peak channel busy ratio is the maximum of its measurements
over 100 ms windows. The sender's measured busy ratio stays at zero
because profile 1 measures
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

``CamCongestionFeedback`` adds a moving source and a background
transmitter. Here ``CamService`` can use the busy ratio reported by
``ItsG5Dcc`` to wait longer before generating another CAM. Compare the
sender’s generation and transmission counts for seed set 0 over 25 s.
The receiver’s counts then show how many updates arrived.

.. code-block:: sh

   for run in $(seq 0 19); do
       rodas --release -u Cmdenv -c CamCongestionFeedback -r "$run"
   done
   opp_scavetool query -l -T s -f 'module =~ "**.vehicle.cam" AND name =~ "cam*:count"' \
       results/CamCongestionFeedback-*profile=1-#0.sca
   python3 doc/plot_summary_feedback.py results results/cam-feedback.png

Feedback changes the question. The fixed replay offers the same 40
packets to both settings. Here the source itself can generate fewer
reports, so compare both the generation count and the receiver’s updates.
A smaller queue loss does not by itself prove that awareness improved.

Profile 1 generates 240 CAMs and transmits 189 with feedback off. With
feedback on, it generates and transmits 155. The smaller gap comes from
creating fewer messages. These are different offered loads, so use
``Load`` above to study admission with identical inputs.

.. figure:: summary-figures/cam-congestion-feedback.png
   :alt: Mean transmissions decrease from 189 to 155 in profile 1 and from 176.8 to 153 in profile 2.

   Compare the two panels for the same profile and feedback setting.
   Each point is one 25 s run. The line marks the mean of seed sets 0–4.

In profile 1 the receiver decoded every transmitted CAM in every run. In
profile 2 without feedback, the sender transmitted 176 or 177 CAMs and
the receiver decoded 173 to 177. With feedback, all five runs
transmitted 153 and the receiver decoded 152 or 153. Check how often the
receiver gets an update even when the sender clears its queue.

The :doc:`road studies <road-studies>` put those messages into moving
traffic and follow their consequences beyond the receiving application.
