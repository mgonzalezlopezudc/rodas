18. Cooperative driving
=======================

.. figure:: figures/landscapes/cooperation.webp
   :alt: Two cars brake near a fallen branch and send warnings to a third car
         behind them.
   :align: center
   :width: 100%

A car may have more than one reason to slow. Cancelling one warning must
leave any other active request in force. In the `overlapping hazard example
<https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/connected/multi-event.md>`_,
the front car issues a warning at 810 ms and the middle car adds another at
1210 ms. The front cancels at 1310 ms. The snapshot still requests
4.5 m/s² and carries the later expiry at 2210 ms because the middle
car's warning remains active. The rear actuator receives the revised
deadline at 1.312146 s. Repeated FlexRay slots do not constitute
new applications of the same snapshot.

Run and predict
---------------

Use the extended INET release build and SUMO dependencies, then source
``setenv``. From ``examples/automotive/connected`` run the `multi-event
configurations <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/connected/multievent.ini>`_.

.. code-block:: sh

   rodas --release -u Cmdenv -f multievent.ini -c MultiEvent -r 0 --sim-time-limit=1.5s --cmdenv-express-mode=false --result-dir=/tmp/multi
   rodas --release -u Cmdenv -f multievent.ini -c MultiCancelLatest -r 0 --sim-time-limit=1.5s --cmdenv-express-mode=false --result-dir=/tmp/cancel-latest

Predict which expiry survives when the second warning is cancelled instead.
The update at 1.412146 s retains the earlier deadline of 1.810 s.
The bounded runs show the cancellation and resulting actuator update
but stop before either expiry. The source study
reports a minimum speed of 10.545 m/s for MultiCancelLatest, compared
with 8.745 m/s in MultiEvent. Observe command serial, cancellation
flag, remaining lifetime, actuator release and sampled speed.
The study places the lowest speed sample after release. SUMO records
motion at discrete steps, so the two timestamps can differ.
In the edition verification, full runs stopped with a null component error
at expiry, so the reported release and minimum speed were not independently
reproduced. The bounded commands above complete before that error.
The :doc:`road studies </showcases/wireless/itsg5/doc/road-studies>` explain
acceptance and action on a warning.

Awareness and merging
---------------------

The separate `awareness experiment <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/awareness/README.md>`_
counts reports and detected objects independently. A pedestrian reports from
0.1 s, while a roadside sensor first observes that pedestrian at 3.8 s.
Coverage and sample timing explain the gap. A stopped-traffic warning also
requires sustained low-speed observations, so a single packet is insufficient.

In the separate `merge experiment <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/merge/README.md>`_,
Control crossings are 9.6 s for the mainline and 11.3 s for the ramp.
Cooperate moves the mainline crossing to 16.0 s while the ramp remains at
11.3 s. The mainline loses 6.4 s and the ramp gains no crossing time in this
comparison. Actual separation is 4.7 s despite an 8 s target. Crossing order
and both journeys are needed to judge the result. These are separate
networks from the overlapping-warning run.

:doc:`ch-failures` asks how to tell an unavailable service from a lost or
invalid command.
