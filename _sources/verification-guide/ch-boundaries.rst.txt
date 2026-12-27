38. Testing timing and concurrency
===================================

.. figure:: figures/landscapes/boundaries.webp
   :alt: An engineer holds a stopwatch as a car’s front wheel reaches a white
         line marked by three cones.
   :align: center
   :width: 100%

A frame finishes decoding just as its slot closes. Is it late? A
timestamp alone cannot tell you. You need to know which clock defines the
deadline and which decision runs first at equality.

Put a probe on each side of the deadline
----------------------------------------

Recall :doc:`/developers-guide/ch-flexray`. A FlexRay controller counts
local oscillator ticks and corrects its schedule as the cluster runs.
Take the observed end of one static slot as time T. Hold the identifier,
cycle, channel and frame contents fixed. Move the completion of decoding
by one representable interval δ on either side of T. This is a paper
experiment. In a simulation, verify that the generated events actually
land at three distinct times after all clock conversions.

.. list-table:: The slot closes at T
   :header-rows: 1
   :class: observation-table

   * - Decoding ends
     - Decision at the slot check
   * - T − δ
     - In time. Decoding has already finished.
   * - T
     - In time. At this timestamp the model processes decoding first.
   * - T + δ
     - Too late. Decoding is still under way.

Check the receive indication for that slot and cycle.
Merely recording that some frame arrived later could count a subsequent
cycle. The `timing notes <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/project/evidence/model/flexray/notes.md>`_
also describe a dynamic trailing sequence, the final part of a dynamic
transmission. The model accepts its milestone at the cutoff. The review
left the corresponding simultaneous-event priority open in the 3.0.1
specification. Keep that distinction when interpreting a passing check.

Use the `FlexRay check list <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/project/evidence/protocol/flexray/checks.md>`_
to find the procedure, then the
`original verification record <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/project/evidence/protocol/flexray/verification.md>`_
to identify the build. Its debug checks used OMNeT++ 6.4.0aipre2 and
``opp_repl`` revision ``6f4ea05fb94e``. A historical result does not tell
you which event ran first in a new topology.

Change clocks
-------------

In :doc:`/users-guide/ch-sumo` the traffic manager advances the road,
publishes a snapshot and submits eligible requests. With the normal
application event order used there, a request issued exactly at 900 ms
misses the 900 ms submission. Assume free flow and a 100 ms traffic step.

**Exercise.** Compare requests at 899.999, 900.000 and 900.001 ms.
Write down the first submission and the first speed sample that could
reflect each request. Would precision to the nearest millisecond suffice?

**Answer.** The first request catches the 900 ms submission and can affect
the 1,000 ms sample. The other two wait until 1,000 ms and can affect
1,100 ms. All three printed times would round to 900 ms. Preserve the
underlying timestamps, event order and step size. Reducing the number
of digits in a report can hide a difference that the simulation retained.

Both models can follow their own boundary rules exactly. In
:doc:`ch-fidelity` we ask what independent evidence would build confidence
in those rules.
