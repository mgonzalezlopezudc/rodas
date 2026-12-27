22. From latency to distance
=============================

.. figure:: figures/landscapes/distance.webp
   :alt: A small gap separates a red hatchback from the braking car ahead.
   :align: center
   :width: 100%

Does an extra traffic step change the gap enough to matter? First calculate
the rear car's travel, then compare it with the moving middle car. Travel
alone is not bumper clearance.

At 12 m/s, one 10 ms step corresponds to 12 × 0.010 = 0.12 m. In one
short-gap case distributed and zonal commands reached the actuator before
the 810 ms traffic update, while domain reached it at 812.146 ms. The first
slower samples were 820 ms and 830 ms. Distributed stopped with 5 cm
clearance. Domain made contact. The extra 12 cm of rear travel exceeds
that margin, but this calculation is specific to the paired trajectories.
The middle car also moves and brakes, so it is not a stationary obstacle.

.. figure:: /experiments/platform/clearance.png
   :width: 100%
   :alt: Contact outcomes for different gaps, braking strengths and delivery conditions

   Each cell is a distributed-layout trial through 4 s. Panels distinguish
   initial speed and middle-car braking. Gap values differ between panels
   and are unevenly spaced. Clear means no recorded contact within the
   window, not a proof of safety beyond it.

Download the :download:`clearance trial table </experiments/platform/clearance.csv>` and :download:`braking trial table </experiments/platform/braking.csv>` to inspect the paired cases.

The `clearance study <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/clearance.md>`_
compares matched speed, braking and gap settings across layouts. The front
car broadcasts while the middle car brakes independently. This differs
from the earlier phase sweep and prevents a change in the rear warning
from changing the immediate leader's command. SUMO car following remains
active. The grid deliberately targets narrow gaps. Six of 12 matched
layout comparisons changed from clear in distributed and zonal to contact
in domain. These are selected settings, not a traffic collision rate.

Try the calculation at 18 m/s and 20 ms. The rear travels 0.36 m in that
interval. That does not by itself establish the change in minimum gap,
because the middle car travels too. At every sample subtract the middle
car's length from the difference between its front position and the rear
car's front position. Compare the minimum of those bumper gaps with SUMO's
contact record.

The `braking study <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/braking.md>`_
uses a wider initial clearance and a 5 s horizon. In outage cases the rear
is still moving at 5 s. Its travel through 5 s is observed, but its final
stopping distance is censored. Do not compare it as though it had stopped.
Some short-gap outage cases also required an 8 s extension. Four contacts
in the additional larger-gap cases appeared only after 4 s. Reproduction
commands and the exact scenario grids are in the linked studies. Use fresh
output directories and the specified build. :doc:`ch-contention` separates
loss from delays among received warnings.
