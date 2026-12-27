20. Designing an experiment
===========================

.. figure:: figures/landscapes/experiment.webp
   :alt: Two researchers time three cars as they pass roadside markers above an
         estuary.
   :align: center
   :width: 100%

One run can show that a command missed a traffic update. It cannot say
how often that happens under a different timing grid. To make that question
testable, specify the population of incident times and compare layouts at
the same incident time and traffic step. The preceding
:doc:`/design-guide/ch-failures` shows why a missing command and a late
command need different observations.

A prediction that can fail
--------------------------

Suppose we predict that domain control first slows later than distributed
control in at least one of the 100 incident times from 800 to 899 ms,
with a 100 ms traffic step. The response is the first rear speed sample
below the initial speed. The control is the distributed layout. A matched
pair holds incident time, step, road, workload and seeds fixed while the
layout changes. Subtract the distributed response time from the domain
response time. Zero means the first samples tie, a positive value means
domain is later, and a negative value would contradict its direction.
This prediction does not claim that any selected offset represents its
frequency in traffic.

Keep the event names distinct throughout this part. **Incident time** is
when the lead vehicle begins braking. A warning **release** is the sender's
submission to the radio service, and **receipt** is acceptance at the rear.
**Actuation** is application of the onboard brake command. The **first speed
change** is the first recorded rear sample below its initial speed. Bumper
**clearance** is the distance from the rear car's front to the middle car's
back. These are different events and can have different timestamps.

Define failure before collecting results. A lost warning has no receipt or
onboard actuation, but the car can still slow through car following. A run
that has not stopped by the horizon has no observed stopping distance. It
is not a zero-distance stop. Report the horizon and include missing warnings
in contact counts. For latency conditional on receipt, state that the
population excludes lost warnings.

Try it
------

Predict whether using the same seeds makes two layouts independent evidence.
The answer is no. The two runs share an incident and are one comparison
unit. Pairing removes some scenario variation, but 100 offsets with fixed
seeds still do not estimate traffic-wide risk. The next chapter checks the
prediction with the saved table. For a new campaign, specify the variable,
control, response, comparison unit, exclusion rules and a result that would
change your mind before running it.

The `research survey <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/research/README.md>`_
was reviewed on 19 December 2026. Its proposed tests describe questions still open at that review. Its `review log <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/research/review-log.md>`_
records the source review. :doc:`ch-phase` turns one question into a
measured comparison.
