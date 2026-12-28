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

How much time is left to brake?
--------------------------------

In the `stopping-margin study <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/risk.md>`_,
the **front car** must decide how often to send its warning. The gap
that matters is behind it, between the **middle car** and the **rear
car**. The sender knows their order on this straight road. It uses
their latest Cooperative Awareness Messages (CAMs) to estimate the gap.

Each report gives the position of a front bumper. Advance that position
by the reported speed times the age of the report. Subtract the rear
car's projected position from the middle car's, then subtract the
middle car's 5 m length. The remaining distance is the bumper gap.

Recall the stopping distance in :doc:`/users-guide/ch-cooperative-driving`.
Here the middle car starts braking immediately. The rear car continues
at its current speed for a time, then brakes. How long can it wait?

.. container:: message-path

   A worked example at 12 m/s with a 5 m gap

   #. **Available** The middle car travels 12² / (2 × 8.5) ≈ 8.47 m while braking. Add the gap to get 13.47 m.
   #. **Required** The rear car needs 12² / (2 × 5.5) ≈ 13.09 m once it starts braking.
   #. **Time left** The rear car can travel about 0.38 m before braking. At 12 m/s that takes about 32 ms.

   The sender assumes constant braking magnitudes of 8.5 and 5.5 m/s².
   This estimate gives a time budget for the entire response, including
   the radio and the electronics. It cannot predict the actual trajectory.

Choose an interval
------------------

The sender calls a budget of **50 ms or less** urgent. That includes
negative budgets, where even immediate braking would leave too little
distance under the assumed model. The same 90 ms submission window
as in :doc:`ch-adaptation` applies.

.. list-table:: Time between submissions in the combined policy
   :header-rows: 1

   * - Information at the sender
     - Below 20% busy
     - At least 20% busy
   * - Urgent
     - 15 ms
     - 15 ms
   * - More than 50 ms left
     - 30 ms
     - 45 ms
   * - Missing or unusable report
     - 15 ms
     - 45 ms

For a quiet channel, compare the last two rows. A usable report can
slow repetitions from 15 to 30 ms. Without that report the sender
falls back to the load-only rule. A missing channel estimate counts
as below 20%.

Inspect episode 2000 in :download:`risk.csv </experiments/platform/risk.csv>`.
The ``risk`` row gives a busy ratio of 0.0848 and an estimated budget
of 100.736 ms. The sender chose 30 ms. The reference budget calculated
from the simulated initial conditions was just 18.75 ms. The sender
had estimated the gap to within 8 cm, yet its assumptions about
braking put the case on the wrong side of the threshold.

Did the change help?
---------------------

Use the ``both`` rows of the :download:`stopping-margin summary </experiments/platform/risk-summary.csv>`.
Compare ``adaptive`` and ``risk`` **in this file**. The earlier chapter's
experiment used different episodes.

Across 128 matched episodes through 6 s, load alone recorded 36 contacts
and the combined rule 27. Nine contacts disappeared and none appeared,
a reduction of 7.03 percentage points.

Apply the paired calculation from :doc:`ch-contention` to nine changed pairs. Two of the 512 direction
patterns put every change on the same side, giving p = 0.00391. The
comparison counts lost warnings too.

Fixed 15 ms recorded 26 contacts but used 1,964 µs of mean sender
airtime against 1,522.25 µs for the combined policy. This secondary comparison does not establish equivalence.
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

In the :download:`capability comparisons </experiments/platform/capability-pairs.csv>`,
compare the point estimates with the conservative bounds. Contacts
fell from 31 to 29. Three disappeared and one appeared, so the net
gain is 2/128 = 1.56 percentage points, below the five-point target.
Only four pairs changed outcome, leaving substantial uncertainty.

Using the exact limits improved urgency classification yet produced
34 contacts. Why? Choosing a different interval also changes which
transmissions encounter competing radio traffic. Classifying a case
correctly cannot guarantee timely delivery.

Try it
------

If the sender estimates 53 ms but the reference budget is 50 ms, which
side of the threshold does each choose? The estimate chooses the relaxed
branch and the reference marks the case urgent. A small gap or capability
error can change that decision. Whether it changes contact depends on
actual delivery and motion. Follow the linked reproduction procedures in
fresh directories, retaining the matched risk data required by the capability
runner. :doc:`ch-deadlines` tests a delivery forecast with separate calibration.
