23. Communicating under adverse conditions
==========================================

.. figure:: figures/landscapes/contention.webp
   :alt: Golden arcs link three vehicles on a rain-soaked quay while a radio
         mast transmits across the harbor.
   :align: center
   :width: 100%

Can repeating a warning help if the processor is busy after reception?
Separate the radio outcome from the later computation. The first accepted
copy triggers the brake command. If every copy is lost, the car can still
slow by following the middle car, but there is no warning-triggered job.

Download the :download:`repetition trials </experiments/platform/resilience.csv>` and :download:`processor summary </experiments/platform/queueing-summary.csv>` for the comparisons below.

Start with the distributed layout in the
`repetition study <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/resilience.md>`_.
Select ``interference = 1``. For each of 48 scenarios compare two runs.
In one the sender submits a warning when braking starts. In the other
it also submits two more copies, 30 and 60 ms later.

Six previously missed warnings reached the receiver. Only three of
those changed the outcome. Contacts fell from 12 to 9 by 5 s, with no
new contacts. The exact paired test gives p = 0.25. The small number
of changed pairs leaves substantial uncertainty.

The domain and zonal layouts avoided contact in the same three
scenarios. Counting those again would make the evidence look stronger
than it is. The seventh configuration changes the interference level,
so keep it separate from the comparison of warning policies.

How does a difference of three contacts give a two-sided p-value of
0.25? Set aside the 45 pairs whose contact outcome was unchanged. If
either direction were equally likely in each independent changed pair,
three pairs would have eight equally likely direction patterns. Two
patterns put all three changes on the same side. Their combined probability
is 2/8. This calculation asks how surprising the split is under that
assumption. It cannot tell you the probability that repetition works on
a new road.

.. figure:: /experiments/platform/resilience.png
   :width: 100%
   :alt: Contact estimates and distribution of first accepted warning copies

   Panel A shows individual contact proportions and 95% Wilson intervals
   for seven configurations of 48 synthetic scenarios through 5 s. Panel B
   groups the distributed repetition runs by the first accepted copy.
   Submission timing does not guarantee timely actuation.

What happens after the warning arrives?
---------------------------------------

In the `queueing study <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/queueing.md>`_,
the processor spends 30 ms of each 40 ms period on a background job.
A brake task can interrupt this work with preemption enabled. Otherwise
it waits. Each of 128 new episodes runs four times, once for each
combination of radio load and processor policy.

.. list-table:: Compare the two processor policies within each load
   :header-rows: 1

   * - Radio load
     - Warnings received under each policy
     - Contacts with preemption
     - Contacts without preemption
   * - Light
     - 121
     - 22
     - 42
   * - Heavy
     - 119
     - 24
     - 43

Under light load, the 121 received warnings waited an average of
12.18 ms for the processor without preemption and zero with preemption.
The other seven warnings never reached the processor. They have no
queueing time. They still count when we ask how many of the 128
episodes ended in contact by 6 s. The study excludes pilot runs and
requires all four runs for every episode.

Try it
------

**Exercise.** Does heavier radio traffic increase the penalty for
making a brake task wait? Calculate the change in contacts when you
disable preemption under each load.

**Answer.** Light traffic gives (42 − 22)/128, or 15.63 percentage
points. Heavy traffic gives (43 − 24)/128, or 14.84 points. The
**interaction** is the difference between the two penalties. Subtract
the unrounded fractions to get (19 − 20)/128, or −0.78 points.

The estimate is small and uncertain. Resampling whole four-run episodes
gave a 95% interval from −3.91 to +1.56 points. The interval includes
zero, so the results leave open whether the benefit of preemption varies
with radio load.

A late warning can arrive just after the processor becomes free. Its
queueing time is zero even if it is too late to prevent contact.
Use the linked study scripts and fresh output directories to repeat
the comparison. :doc:`ch-adaptation` asks what the sender could learn
about the channel before choosing when to transmit.
