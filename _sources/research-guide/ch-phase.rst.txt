21. When time resolution matters
================================

.. figure:: figures/landscapes/phase.webp
   :alt: Two cars pass evenly spaced lights along a coastal road, illustrating
         successive traffic updates.
   :align: center
   :width: 100%

Should a designer choose a traffic step from the mean delay alone? Predict
what happens when the same warning moves from 898 ms to 895 ms and then
899 ms. The two layouts use the same incident and step in each comparison.
Only the onboard layout changes. Recall the command path in
:doc:`/users-guide/ch-automotive-platform` before following its effect on
motion. Review :doc:`the traffic update order </users-guide/ch-sumo>` if
you are unsure when a request first affects a speed sample.

Mark the boundary
-----------------

At 898 ms the distributed actuator applies the command at 899.486 ms and
the domain actuator at 902.146 ms. The 900 ms traffic update falls between
them. With a 100 ms step the first lower speed samples are 1000 and 1100 ms.
The difference in application is only 2.660 ms, yet the samples differ by
100 ms. At 895 ms both commands make the 900 ms submission. At 899 ms both
miss it. Their first lower samples are respectively 1000 ms and 1100 ms in
both layouts. At a traffic boundary the simulation publishes a sample before
submitting newly queued commands to SUMO. The command can then affect the following
sample, which explains the extra step between submission and observation.
For this free-flow case the first lower sample is at the second step boundary
strictly after actuation. This rule must be checked
again when other controllers or car following constrain motion.

.. figure:: /experiments/platform/phase.png
   :width: 100%
   :alt: Actuator delay by incident time and heat map of first response differences

   Panel A shows actuator delay in milliseconds from incident to application
   across the 800–899 ms incident grid. The domain pattern repeats with the
   5 ms FlexRay cycle, while the other traces overlap at this scale. Panel B
   shows the paired difference in first lower speed sample for six SUMO steps
   and the same 100 incident times. A pale cell is a tie. The horizontal
   bands reflect the traffic step as well as command timing.

Count the pairs
---------------

Download :download:`phase.csv </experiments/platform/phase.csv>` and
:download:`comparison.csv </experiments/platform/comparison.csv>`. For each
step and incident, subtract distributed ``reaction_ms`` from domain
``reaction_ms``. Repeat with zonal in place of domain. The reaction column
is elapsed time from the incident, so subtraction gives the same difference
as subtracting absolute response times. A positive value means the first
lower speed sample occurred later in the domain or zonal layout.
For the 898 ms incident with a 100 ms step, find 102 ms in the distributed
row and 202 ms in the domain row. The difference is 100 ms. To recover
the absolute times, add 898 ms to each value.

.. list-table:: Domain relative to distributed over 100 incident times per step
   :header-rows: 1

   * - SUMO step
     - Later
     - Same
     - Mean extra time
     - Maximum
   * - 1 ms
     - 100
     - 0
     - 3 ms
     - 5 ms
   * - 5 ms
     - 60
     - 40
     - 3 ms
     - 5 ms
   * - 10 ms
     - 30
     - 70
     - 3 ms
     - 10 ms
   * - 20 ms
     - 15
     - 85
     - 3 ms
     - 20 ms
   * - 50 ms
     - 6
     - 94
     - 3 ms
     - 50 ms
   * - 100 ms
     - 3
     - 97
     - 3 ms
     - 100 ms

Zonal ties distributed in all 600 pairs. No domain pair is earlier. The
1 ms sweep has equal numbers of 1, 2, 3, 4 and 5 ms differences. At larger
steps, the 5 ms schedule repeats inside each step. A coarser step makes
boundary crossings less frequent on this grid, but each crossing costs more
sampled time. For example, 15 cases at 20 ms contribute 300 ms in total.
Three cases at 100 ms also contribute 300 ms. Dividing either by 100 gives 3 ms. The equal means conceal changes
in both frequency and magnitude. The mean onboard delay difference is about
2.661 ms and need not equal the sampled 3 ms mean.

Try another boundary
--------------------

Before inspecting the table, predict the first slower samples for an
incident at 896 ms with a 100 ms step. Distributed applies at 897.486 ms
and domain at 902.146 ms. The answer is 1000 and 1100 ms. Compare with 895
and 899 ms to see where the tie changes. These 100 selected integer offsets
use fixed seeds and one clock alignment. Three of 100 is a grid count, not
a probability for road traffic. Noncommensurate steps and submillisecond
phases could give different results.

The `phase study <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/phase-study.md>`_
provides checks and the separate full reproduction procedure. Its sweep
runs for 1.15 s, while the introductory six-run lesson runs for 1.2 s.
Both measure onset. Neither follows braking through warning expiry. Continue to
:doc:`ch-distance` for a different scenario with an independently braking
middle car.
