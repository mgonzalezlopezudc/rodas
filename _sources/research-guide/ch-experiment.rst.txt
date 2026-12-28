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

Our prediction is that for at least one incident time the rear car
will slow later under domain control than under distributed control.
Try all 100 incident times from 800 to 899 ms in 1 ms increments. Keep
the traffic step at 100 ms. Record when the first rear speed sample
falls below the initial speed.

For each incident, hold the road, workload and seeds fixed and change
only the layout. Those two runs form a **matched pair**. Subtract the
distributed response time from the domain response time. Zero means
the samples tie. A negative value means the domain layout responds
earlier in that pair. One positive value supports the prediction.
If every pair is zero or negative, the prediction fails on this grid.
The grid says nothing about how often these incident times occur on
the road.

Which clock reading belongs in the comparison?
----------------------------------------------

.. container:: message-path

   From the front car's decision to the rear car's motion

   #. **Release** The front car submits the warning to the radio service.
   #. **Receipt** The rear car accepts the warning.
   #. **Actuation** The rear actuator applies the onboard command.
   #. **Motion** The first recorded rear speed below its initial value appears.

   Use the incident, when the front car begins braking, as the time
   origin. In this experiment the first submission coincides with the
   incident. Later copies have their own submission times.

A speed sample describes one car. **Clearance** depends on two. Measure
from the rear car's front bumper to the middle car's rear bumper.

Define failure before collecting results. In this warning path a lost warning
has no receipt or warning-triggered onboard actuation, but the car can still
slow through car following. A run that has not stopped by the horizon has
no observed stopping distance. Leave that value missing instead of
entering zero. Report the horizon and include missing warnings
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
