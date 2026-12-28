26. Scheduling against deadlines
================================

.. figure:: figures/landscapes/deadlines.webp
   :alt: From behind the steering wheel, a driver sees the car ahead brake.
         Three arcs above its roof show the warning transmissions.
   :align: center
   :width: 100%

A warning arrives 45 ms after braking begins. Is that early enough?
Suppose the rear car has 50 ms to begin braking and its processor needs
8 ms. Even with no other delay, the command would reach the actuator
at 45 + 8 = 53 ms. The warning arrived before the 50 ms deadline,
but braking would begin 3 ms late.

The `deadline study <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/deadline.md>`_
asks whether the sender can spend its three transmissions more effectively.
It chooses 15 or 30 ms between submissions. The decision has two inputs.
How long can the warning spend on the radio path? How often has each
spacing delivered a warning within that time under similar traffic?

What changed since the last study?
------------------------------------

In :doc:`ch-urgency`, a 15 ms interval gave the sender six chances
and a 30 ms interval gave it three. Here **every policy submits exactly
three warnings**. Set the first submission to time zero. With 15 ms
spacing the others come at 15 and 30 ms. With 30 ms spacing they come
at 30 and 60 ms. The choice is whether to use all three chances early
or save the last one for later.

Make one decision
-----------------

Find episode 3068 in the :download:`trial records </experiments/platform/deadline.csv>`
and select the ``deadline`` row. Follow the estimates available to the
sender at the start of braking.

.. container:: message-path

   The sender's calculation in episode 3068

   #. **70.02 ms** Estimate the time left to begin braking from vehicle reports.
   #. **65.79 ms** Reserve 4 ms for the processor and 0.234 ms for the rest of the onboard path.
   #. **60 ms** Round down to the next available 10 ms table entry.
   #. **15 ms** Choose the spacing with more timely receipts in this row.

   The sender knows the processor setting. The extra 0.234 ms is a median
   from earlier runs. Actual queueing can still make an individual command late.

Open the :download:`calibration table </experiments/platform/deadline-calibration.csv>`.
The channel was busy for 8.48% of the observation interval. That falls
below the 20% threshold, so use ``busy = 0``. In the 60 ms row, 63 of
64 trials delivered in time at 15 ms spacing and 62 at 30 ms. The
sender picks 15 ms. A tie would also select 15 ms.

The table covers deadlines from 0 to 100 ms. Use the nearest endpoint
if the remaining time falls outside that range. If a vehicle report is
unusable, skip the table and select 15 ms below 20% busy or 30 ms
otherwise.

**Exercise.** Ignore the onboard time and use the 70 ms row. Does the
choice change?

**Answer.** Yes. Now 30 ms wins by 64 to 63. In this episode the first
submission reached the receiver either way. A different decision need
not produce a different outcome.

Evaluate on new episodes
------------------------

Episodes 2000–2127 from the previous study supply the calibration
counts. For the old 15 ms runs, count a first receipt only if it came
from one of the first three submissions. Keep **all** the trials in
the denominator, including lost warnings and those first received
from later copies.

Freeze the table before testing episodes 3000–3127. Choosing and evaluating a rule on the same
deliveries could reward a chance pattern in those particular runs.

The comparison keeps the 50 ms urgency threshold from
:doc:`ch-urgency` but simplifies the rule. It uses 15 ms for urgent
cases and 30 ms for relaxed ones. The old 45 ms option is gone. Two controls always use 15 or 30 ms.
The study excludes pilots and requires complete matched episodes.

Did one rule buy earlier delivery by using more airtime? All four sent
three warnings per episode, using 744 µs of airtime. Including other
traffic from the same sender, each policy averaged 1,221.625 µs on air
in the 300 ms measurement window.

.. figure:: /experiments/platform/deadline.png
   :width: 100%
   :alt: Calibration delivery differences and evaluation contact rates

   Panel A compares receipt probability by calibrated deadline and load.
   Positive differences favor 15 ms spacing. Panel B shows contact rates
   through 6 s for 128 fresh evaluation episodes per policy. The final two
   rows replay matched fixed runs and do not add independent episodes.

The :download:`evaluation summary </experiments/platform/deadline-summary.csv>`
counts contacts across all 128 episodes, including lost warnings.
The threshold rule recorded 35 contacts and the deadline rule 32.
In the :download:`paired comparisons </experiments/platform/deadline-pairs.csv>`,
three contacts disappeared and none appeared. The reduction of 3/128,
or 2.34 percentage points, falls short of the five-point target.
The exact paired test gives p = 0.25, as in :doc:`ch-contention`.

Try it
------

**Exercise.** Compare fixed 15 ms with the deadline rule. Both reached
117 receivers within 50 ms. Did they perform equally at the brakes?

**Answer.** Fixed 15 ms met the reference actuation deadline in 99
episodes and recorded 30 contacts. The deadline rule met it in 98 and
recorded 32. The reference deadline uses the true simulated initial
conditions. The sender has to estimate its budget from reports. In
episode 3068 the reference was only 8.33 ms despite the sender's
70.02 ms estimate.

Would a real cap of three submissions have changed the calibration?
The study repeated the 128 calibration episodes at 15 ms spacing with
that cap. All 22 combinations of channel load and deadline gave the same
counts and choices. These reruns check the table. They add no new
evaluation episodes. :doc:`ch-reproduction`
shows how to preserve the inputs and results of each run.
