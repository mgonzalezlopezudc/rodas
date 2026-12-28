22. From latency to distance
=============================

.. figure:: figures/landscapes/distance.webp
   :alt: A small gap separates a red hatchback from the braking car ahead.
   :align: center
   :width: 100%

In Chapter 21 the rear car first slowed one traffic step later in
some runs. Would that extra step ever change whether two cars touch?
To find out, move the cars closer and follow **both** of them until
they stop or make contact.

The `clearance study <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/clearance.md>`_
changes the road experiment. At 808 ms the front and middle cars
begin their braking maneuvers. Only the front car sends a warning.
The middle car brakes independently, so changing the warning path in
the rear car leaves its immediate leader's command alone. SUMO still
models how the rear driver follows that leader.

Read one pair of runs
---------------------

Open :download:`clearance.csv </experiments/platform/clearance.csv>`.
Choose 12 m/s, middle-car deceleration 8 m/s² and an initial bumper
gap of 3.05 m. Select ``output_ms = 0`` and ``outage = 0``. The traffic
step is now 10 ms.

**Check the time origin.** In this file ``actuator_ms`` is a simulation
timestamp. Subtract the 808 ms incident time to obtain the delay.
For example, 809.488 − 808 = 1.488 ms. In Chapter 21 the
``actuator_ms`` column already contained the delay.

.. list-table::
   :header-rows: 1

   * - Layout
     - Actuation
     - First lower speed
     - Outcome
   * - Distributed
     - 809.488 ms
     - 820 ms
     - 5 cm to spare
   * - Domain
     - 812.146 ms
     - 830 ms
     - Contact at 2,660 ms
   * - Zonal
     - 809.507 ms
     - 820 ms
     - 5 cm to spare

The distributed and zonal commands make the 810 ms update. The domain
command misses it. At 12 m/s the rear car travels 12 × 0.010 = 0.12 m
in one step. That distance exceeds the 5 cm margin. To establish contact
we still need the two trajectories. In the domain row, the first overlap
and the SUMO contact record agree at 2,660 ms.

How often did the outcome change?
---------------------------------

The figure varies road conditions and delivery settings within the
distributed layout. Use the matched rows in the table you downloaded
to compare layouts.

.. figure:: /experiments/platform/clearance.png
   :width: 100%
   :alt: Contact outcomes for different gaps, braking strengths and delivery conditions

   Each cell is a distributed-layout trial through 4 s. Panels distinguish
   initial speed and middle-car braking. Gap values differ between panels
   and are unevenly spaced. Clear means no recorded contact within the
   window, not a proof of safety beyond it.

In six of the 12 matched comparisons the distributed and zonal cars
stopped short while the domain car made contact. The study deliberately
selected gaps near the point of contact. Extrapolating six out of 12
to ordinary traffic would require a representative distribution of gaps.

Try the calculation at 18 m/s and 20 ms. The rear travels 0.36 m in that
interval. That does not by itself establish the change in minimum gap,
because the middle car travels too. At every sample subtract the middle
car's length from the difference between its front position and the rear
car's front position. Compare the minimum of those bumper gaps with SUMO's
contact record.

The `braking study <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/braking.md>`_
uses a wider initial clearance and a 5 s horizon. Check the
:download:`braking trials </experiments/platform/braking.csv>`. In outage
cases the rear car is still moving at 5 s. Its final stopping distance
is **censored**. We know how far it has traveled so far, but the run ends
before we see it stop.

Some short-gap outage cases also required an 8 s extension. Four contacts
in the additional larger-gap cases appeared only after 4 s. Reproduction
commands and the exact scenario grids are in the linked studies. Use fresh
output directories and the specified build. :doc:`ch-contention` separates
loss from delays among received warnings.
