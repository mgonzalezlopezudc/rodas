24. Adapting to congestion
==========================

.. figure:: figures/landscapes/adaptation.webp
   :alt: A red car approaches a queue on a stone bridge. Arcs above the
         vehicles show activity on the shared radio channel.
   :align: center
   :width: 100%

Should a sender space repetitions from its current channel measurement?
The answer depends on what that measurement can reveal at the instant of
the decision. The sender chooses once at brake onset. Later traffic cannot
inform that choice unless the experiment explicitly supplies advance notice.

Download the :download:`adaptive summary </experiments/platform/adaptive-summary.csv>` and :download:`onset pairs </experiments/platform/onset-pairs.csv>` to check the counts.

The `adaptive study <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/adaptive.md>`_
compares five policies on the same 128 episodes, half at each offered load.
A light-channel reading selects 15 ms spacing and a heavy reading selects
45 ms. Fixed 30 ms is the main control. Both policies recorded 32 contacts
by 6 s, but adaptive avoided four and added four in matched episodes. Equal
totals therefore do not mean the same cars benefited. Adaptive reached 113
cars by 50 ms against 107 with fixed 30 ms, yet at 90 ms the counts were
117 and 120. It also used 25.8% more mean sender airtime. The time window
and endpoint matter. All episodes, including missing warnings, enter these
counts. Pilot cases are excluded.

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
changes the burst start while pairing 64 episodes at six offsets. A
measured policy uses the latest congestion estimate. An announced policy
is given the competing transmitter's schedule, with no modeled announcement
message or signaling cost. Across the five offsets overlapping the warning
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
none. That is a missed opportunity for the controller, but too few changed
outcomes to establish an effect. A false announcement changed 36 intervals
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
