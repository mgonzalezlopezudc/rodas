25. Predicting urgency
======================

.. figure:: figures/landscapes/urgency.webp
   :alt: A driver’s rear-view mirror shows one car close behind and a second
         farther back around the bend.
   :align: center
   :width: 100%

Should the sender spend its fastest repetitions on the vehicle with the
least time to brake? It must estimate that time from information available
before sending. The true simulated braking limits are useful for diagnosis,
but they are not automatically available to a real sender.

Download the :download:`stopping-margin summary </experiments/platform/risk-summary.csv>` and :download:`capability comparisons </experiments/platform/capability-pairs.csv>` to check the paired results.

The `stopping-margin study <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/risk.md>`_
estimates the rear car's delay budget from received position and speed
reports and assumed braking limits. A budget is the time the rear could
continue at its current speed before braking must begin under the model.
The estimate depends on how hard both vehicles can brake.

The front sender projects reports to onset, subtracts vehicle length to
estimate the gap and selects 15 ms spacing when the estimated budget is at
most 50 ms. Otherwise it uses the load-based selection. Missing or unusable
reports invoke a load-only fallback.

Compare 128 matched episodes through 6 s. Load alone recorded 36 contacts
and the combined rule 27. Nine contacts disappeared and none appeared,
a reduction of 7.03 percentage points. Apply the paired calculation
from :doc:`ch-contention` to nine changed pairs. Two of the 512 direction
patterns put every change on the same side, giving p = 0.00391. The
comparison counts lost warnings too. Fixed 15 ms recorded 26 contacts and
used more airtime. This secondary comparison does not establish equivalence.
Two episodes with missing reports are excluded from the estimate-versus-
reference plot, but remain in outcome counts. Pilot episodes are excluded.

.. figure:: /experiments/platform/risk.png
   :width: 100%
   :alt: Contact probabilities and estimated against reference stopping budgets

   Panel A shows contact proportions and individual 95% Wilson intervals
   across 128 episodes per policy through 6 s. Panel B compares estimated
   and reference budgets in milliseconds for the 126 episodes with usable
   reports. Points on opposite sides of the 50 ms threshold are classified
   differently. The reference uses simulated initial conditions.

How accurate must braking estimates be?
---------------------------------------

The `capability study <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/capability.md>`_
reuses these 128 episodes and changes only the assumed braking capabilities
for the additional policy runs. Point estimates add independent errors of
up to 0.5 m/s². Conservative bounds use a stronger leader and a weaker
follower within those bounds. Exact simulated limits are a diagnostic
comparison, not a radio measurement. All use the same reported gap and
fallback when reports are missing.

The point and conservative policies recorded 31 and 29 contacts. Three
contacts were avoided and one added, so the net gain is 2/128 = 1.56
percentage points, below the five-point target. Exact limits recorded 34
contacts despite improving urgency classification. Why can a more accurate
estimate lead to a worse outcome? Changing the spacing also changes which
transmissions encounter competing radio traffic. Only four pairs changed
their contact outcome, so the evidence for a reduction is weak. The study
varies the assumed error to see how sensitive the result is to it.

Try it
------

If the sender estimates 53 ms but the reference budget is 50 ms, which
side of the threshold does each choose? The estimate chooses the relaxed
branch and the reference marks the case urgent. A small gap or capability
error can change that decision. Whether it changes contact depends on
actual delivery and motion. Follow the linked reproduction procedures in
fresh directories, retaining the matched risk data required by the capability
runner. :doc:`ch-deadlines` tests a delivery forecast with separate calibration.
