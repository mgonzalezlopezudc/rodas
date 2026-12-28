24. Adapting to congestion
==========================

.. figure:: figures/landscapes/adaptation.webp
   :alt: A red car approaches a queue on a stone bridge. Arcs above the
         vehicles show activity on the shared radio channel.
   :align: center
   :width: 100%

How much should a sender trust a quiet channel? When braking begins,
it must choose the spacing between repeated warnings. A measurement
tells us how busy the channel **has been**. A burst of traffic could
still begin a moment later.

The `adaptive study <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/adaptive.md>`_
compares five policies in the same 128 episodes, half at each load.
Start with just two. The adaptive policy chooses 15 ms spacing on a
lightly loaded channel and 45 ms on a busy one. The control always
uses 30 ms.

How many chances does the sender get?
-------------------------------------

Start the clock when braking begins. The sender submits a warning at
0 ms and repeats at the chosen interval **before** 90 ms. No submission
is allowed at 90 ms itself. Each column in the diagram spans 15 ms.
A dot marks a submission at the start of that interval.

.. raw:: html

   <figure class="bit-chart" aria-label="Warning submissions in the first 90 milliseconds">
     <p>One window, three schedules</p>
     <div>Time since braking began (ms)</div>
     <div class="bits" style="--cells: 6">
       <span>0</span><span>15</span><span>30</span><span>45</span><span>60</span><span>75</span>
     </div>
     <div>Every 15 ms · six submissions</div>
     <div class="bits" style="--cells: 6" aria-label="0, 15, 30, 45, 60 and 75 ms">
       <span class="key">●</span><span class="key">●</span><span class="key">●</span><span class="key">●</span><span class="key">●</span><span class="key">●</span>
     </div>
     <div>Every 30 ms · three submissions</div>
     <div class="bits" style="--cells: 6" aria-label="0, 30 and 60 ms">
       <span class="key">●</span><span></span><span class="key">●</span><span></span><span class="key">●</span><span></span>
     </div>
     <div>Every 45 ms · two submissions</div>
     <div class="bits" style="--cells: 6" aria-label="0 and 45 ms">
       <span class="key">●</span><span></span><span></span><span class="key">●</span><span></span><span></span>
     </div>
     <p>Each dot is a request to the radio. A busy channel can delay the transmission, and the receiving car may miss it.</p>
   </figure>

The sender uses its channel busy ratio at the instant of braking.
Below 20% it chooses the first row. At or above 20% it chooses the
last row. If the estimate is missing, it uses the first row. These
are choices for this experiment.

Which schedule helps the rear car?
-----------------------------------

Read the :download:`adaptive summary </experiments/platform/adaptive-summary.csv>`
for the 50 ms and contact counts. For the 90 ms counts, open
:download:`adaptive.csv </experiments/platform/adaptive.csv>` and count
rows with a recorded ``latency_ms`` of at most 90 for each policy.

.. list-table::
   :header-rows: 1

   * - Outcome across 128 episodes
     - Adaptive
     - Fixed 30 ms
   * - Warning received by 50 ms
     - 113
     - 107
   * - Warning received by 90 ms
     - 117
     - 120
   * - Cars made contact by 6 s
     - 32
     - 32

The early advantage reverses by 90 ms. Even the tie at 6 s hides
a difference. Match the episodes one by one and you find four in
which adaptation avoided contact and four in which it added one.
Mean sender airtime rose by 25.8%. These counts include lost warnings
and exclude pilot runs.

.. figure:: /experiments/platform/adaptive.png
   :width: 100%
   :alt: Contacts, timely delivery and sender airtime for warning policies

   Panels A and B count episodes with contact and receipt by 50 ms,
   respectively, in 64 light and 64 heavy-load episodes per policy.
   Panel C shows mean sender airtime over 300 ms. The policies are paired
   within episodes. Lower is preferable in A and C, higher in B.

Can a sensor see a burst before it starts?
------------------------------------------

The `onset study <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/onset.md>`_
changes when the burst starts. In the :download:`onset pairs
</experiments/platform/onset-pairs.csv>`, each of 64 episodes appears
at six offsets.

A measured policy uses the latest congestion estimate. An announced policy
is given the competing transmitter's schedule, with no modeled announcement
message or signaling cost.

Across the five offsets overlapping the warning
window, advance notice avoided 11 contacts and added four compared with
the measured policy. The +100 ms offset is a control outside that window.
That leaves 64 × 5 = 320 pairs, with a net reduction of 7/320, or 2.19
percentage points. This falls short of the five-point target.

How uncertain is that estimate? The same episode appears at five offsets.
To keep those observations together, draw 64 episodes with replacement,
keeping both policies and all offsets together. Recalculate the reduction
over the five overlapping offsets. The study repeated this procedure
10,000 times. The resulting **paired bootstrap** gives a 95% interval
from −0.31 to +5.63 percentage points. It includes both
zero and the target, so the estimate alone cannot settle the decision.

The `local sensing study <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/localbusy.md>`_
compares the controller estimate, a local radio measurement and assumed
notice in 64 matched episodes per condition. With an early burst the local
reading detected a busy channel in 56 cases where the controller was still
below threshold. It changed 31 decisions, avoided one contact and added
none. Only one outcome changed, so the size of the benefit is uncertain.

What if the forecast is wrong? A false announcement changed 36 intervals
and avoided one contact. The false notice changes the sender’s choice even
though the predicted burst never occurs. One such comparison cannot
establish the effect of false alerts in general.
Randomizing the competitor phase and a simultaneous-start control expose
sensitivity to precise packet timing.

Try it
------

Predict whether a busy reading at onset can describe a burst starting 20 ms
later. It cannot observe that future burst. Compare that limitation with the
announced policy's supplied schedule, then identify the extra communication
and prediction errors a real announcement would require. The linked studies
provide separate reproduction commands and fixed inputs. They reject missing
matched runs and exclude their pilot episodes. Continue to :doc:`ch-urgency`
for a different input to the sender's decision.
