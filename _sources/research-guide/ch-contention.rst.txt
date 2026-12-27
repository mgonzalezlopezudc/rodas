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

In the `repetition study <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/resilience.md>`_,
48 scenarios each run with a single submission and three submissions.
The latter occur at onset and 30 and 60 ms later. For distributed control,
contacts fell from 12 to 9 by 5 s. Six previously missed warnings reached
the receiver, but only three avoided contact. No paired contact was added.
The exact paired test gives p = 0.25. The small number of changed pairs
leaves substantial uncertainty. Count one scenario once when combining
layouts, because they share the same scenario.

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

Processor contention provides a different mechanism. The
`queueing study <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/queueing.md>`_
uses 128 fresh episodes in four matched combinations of radio load and
processor policy. The brake task either interrupts a 30 ms background job
in a 40 ms period or waits. Under light load 121 warnings arrived under each
policy. Mean wait among those received was 0 ms with preemption and 12.18 ms
without. Contacts by 6 s were 22 and 42 out of all 128 episodes. Under heavy
load the corresponding counts were 24 and 43, with 119 warnings received.
Lost warnings remain in the contact denominator. Pilots are excluded and
incomplete matched sets are rejected.

Try it
------

Calculate the light-load contact increase from waiting. The answer is
20/128, or 15.63 percentage points. For heavy load it is 19/128, or 14.84
points. To measure the **interaction**, subtract the light-load penalty
from the heavy-load penalty. That gives 19/128 − 20/128, or approximately
−0.78 percentage points. Resampling complete
four-run episodes gave a 95% interval from −3.91 to +1.56 points, so these
results do not establish that radio load changes the benefit of preemption.
A late warning can arrive after the background job finishes and still be
too late to prevent contact. Zero processor wait therefore does not imply
that the entire warning path was timely. Use the linked study scripts and
fresh output directories to reproduce each campaign. :doc:`ch-adaptation` asks what the
sender knew before choosing its spacing.
