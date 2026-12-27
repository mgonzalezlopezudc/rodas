26. Scheduling against deadlines
================================

.. figure:: figures/landscapes/deadlines.webp
   :alt: From behind the steering wheel, a driver sees the car ahead brake.
         Three arcs above its roof show the warning transmissions.
   :align: center
   :width: 100%

Can a sender choose warning spacing using the time left for delivery?
A useful decision must account for processing after receipt. A warning that
arrives within a common 50 ms cutoff may still reach the actuator too late.

Download the :download:`evaluation summary </experiments/platform/deadline-summary.csv>` and :download:`paired comparisons </experiments/platform/deadline-pairs.csv>` to check the results.

The `deadline study <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/deadline.md>`_
uses the sender's estimated stopping budget and subtracts a configured
processor time (1, 4 or 8 ms) plus 0.234 ms. The latter is the median
delay left between receipt and actuation after accounting for the processor
in the calibration runs. The sender knows the processor setting but cannot
predict the exact queueing delay. A lookup table then selects 15 or 30 ms
spacing for three submissions. The table estimates first-receipt probability
by deadline and traffic load, including episodes with no receipt in the
denominator. The sender chooses the spacing with the larger estimate,
breaking ties in favor of 15 ms. Episodes 2000–2127 calibrate the table.
Freeze it before evaluating the four policies on fresh episodes 3000–3127. The
fixed-spacing runs are paired controls, and a stopping-threshold rule is the
primary comparison. Pilots are excluded, missing warnings count as failures
and incomplete matched sets are rejected.

.. figure:: /experiments/platform/deadline.png
   :width: 100%
   :alt: Calibration delivery differences and evaluation contact rates

   Panel A compares receipt probability by calibrated deadline and load.
   Positive differences favor 15 ms spacing. Panel B shows contact rates
   through 6 s for 128 fresh evaluation episodes per policy. The final two
   rows replay matched fixed runs and do not add independent episodes.

The threshold rule recorded 35 contacts and deadline rule 32. Deadline
avoided three contacts and added none. That is 3/128 = 2.34 percentage
points, below the five-point target, with exact paired p = 0.25. Fixed
15 ms recorded 30 contacts. All policies used three warning submissions
and 744 µs warning airtime per episode. Fixed 15 ms and deadline both
reached 117 cars by 50 ms, but their commands met the reference actuation
deadline in 99 and 98 episodes respectively. The reference deadline uses
true simulated initial conditions and is used for evaluation, not supplied
as a future observation to the sender. Thus the sender’s estimated budget
and the reference used to score an actuation can differ.

Try it
------

Why is calibrating and evaluating on the same episodes a poor test? The
lookup could select intervals that fit those particular deliveries. Holding
out the 128 evaluation episodes makes the reported comparison a test on new
scenario draws, though both samples share the modeled distribution. A
separate audit reruns the calibration with the first-three-submission cap
and checks the table selections. It does not enter evaluation. Reproduce the
campaign and audit in separate directories using the linked commands. The
observed improvement is a result, but it does not meet the study's target.
Continue to :doc:`ch-reproduction` to preserve the evidence behind it.
