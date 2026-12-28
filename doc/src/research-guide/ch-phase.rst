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

Start with the 898 ms incident. The distributed actuator applies the
command at 899.486 ms. The domain actuator applies it at 902.146 ms.
The two times are only **2.660 ms** apart, but the 900 ms traffic
update falls between them.

At each boundary SUMO advances the vehicles. The manager reads their
speeds, then submits requests that were ready before that boundary.
Read across the table to see what the manager can do with each command.

.. list-table::
   :header-rows: 1

   * - Update
     - Distributed
     - Domain
   * - 900 ms
     - Read 15 m/s, then submit.
     - Read 15 m/s. The command has yet to arrive.
   * - 1,000 ms
     - Observe the first lower speed.
     - Read 15 m/s, then submit.
   * - 1,100 ms
     - Continue braking.
     - Observe the first lower speed.

Move the incident to 895 ms. Both commands now make the 900 ms
submission, so both cars first slow at 1,000 ms. Move it to 899 ms
and both miss that submission. Both first slow at 1,100 ms.

In this free-flow case, mark the first boundary strictly after
actuation for submission, then the next one for the first visible
effect. If another vehicle or controller already limits the speed,
you will need a control run to isolate the effect of this command.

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

In :download:`phase.csv </experiments/platform/phase.csv>`, select
``step_ms = 100`` and ``event_ms = 898``. The event time is a timestamp.
Both ``actuator_ms`` and ``reaction_ms`` are **delays from that event**.

* In the distributed row, add 1.486 ms to 898 ms to recover the
  actuator time, 899.486 ms. Add 102 ms to 898 ms to recover the
  first lower speed sample, 1,000 ms.
* In the domain row, the same additions give 898 + 4.146 = 902.146 ms
  and 898 + 202 = 1,100 ms.

For each matched pair, subtract the distributed ``reaction_ms`` from
the domain value. Here the difference is 202 − 102 = **100 ms**.
The common event time cancels. A positive difference counts in the
*Later* column below. Repeat with zonal in place of domain and compare
your counts with :download:`comparison.csv </experiments/platform/comparison.csv>`.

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

The 100 ms row answers the question from Chapter 20. The domain car
first slowed later in three pairs and tied in 97. **One later pair
would have been enough** to support our prediction. Across all six
step sizes the zonal and distributed layouts tied in all 600 pairs.

Why does every row have a mean of 3 ms? At 20 ms, 15 pairs contribute
20 ms each and 85 contribute zero. At 100 ms, just three pairs
contribute 100 ms each. Both sums are 300 ms over 100 pairs. The
coarser step makes a difference less frequent on this grid, but each
difference is larger.

The 1 ms row is different. Every pair differs, with 20 differences
each of 1, 2, 3, 4 and 5 ms. Their mean is also 3 ms. This measures the
delay between sampled responses. The mean difference between actuator
times is about 2.661 ms.

Try another boundary
--------------------

**Exercise.** Set the incident to 896 ms with a 100 ms step. The
distributed command arrives at 897.486 ms and the domain command at
902.146 ms. Which column should get this pair?

**Answer.** Count it under *Later*. The first lower speeds appear at
1,000 and 1,100 ms. The grid uses fixed seeds and one alignment of the
clocks. The fraction 3/100 describes that grid. To estimate a probability
for road traffic we would need to know how incident times are distributed
relative to both clocks.

The `phase study <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/phase-study.md>`_
provides checks and the separate full reproduction procedure. Its sweep
runs for 1.15 s, while the introductory six-run lesson runs for 1.2 s.
Both measure onset. Neither follows braking through warning expiry. Continue to
:doc:`ch-distance` for a different scenario with an independently braking
middle car.
