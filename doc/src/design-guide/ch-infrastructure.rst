17. Connecting vehicles to infrastructure
=========================================

.. figure:: figures/landscapes/infrastructure.webp
   :alt: Blue arcs show an ambulance sending a priority request as it
         approaches a red traffic light.
   :align: center
   :width: 100%

An intersection can answer a priority request only if it can associate the
request with a vehicle and a mapped approach. A lane map tells the vehicle
which intersection and lane it is approaching. A signal indication describes
the present phase. A request adds the station identity, intended intersection
and estimated arrival. The response must match the request before the car
can treat it as its own.

The `corridor experiment <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/communications.md>`_
uses two roadside controllers and two competing ambulance approaches.
At the first controller, station 501 wins over 502 by the local earliest
arrival rule, with station ID resolving a tie. Replies arrive 4.224 and
3.224 ms after the respective submissions. At 1.2 s the manager submits a
phase change, yellow appears in the 1.3 s snapshot and green in the 3.3 s
snapshot. The eastbound grant arrives at 1.305224 s. At that point the
light is still yellow. To learn when the vehicle sees green, check the
signal state in the traffic snapshots.

.. figure:: /showcases/automotive/communications/doc/media/priority.svg
   :alt: Priority requests and signal decisions at the intersection

   A request and its response are linked to an approach. The actual phase
   must still be observed in the traffic simulation.

Compare journeys
----------------

Use the extended INET release build and the project's SUMO dependencies.
After sourcing ``setenv``, run from ``showcases/wireless/itsg5/sumo`` using
the `intersection configurations <https://github.com/mgonzalezlopezudc/rodas/blob/main/showcases/wireless/itsg5/sumo/intersection.ini>`_.

.. code-block:: sh

   rodas --release -u Cmdenv -f intersection.ini -c DemandFixed -r 0 --result-dir=/tmp/fixed
   rodas --release -u Cmdenv -f intersection.ini -c DemandRequests -r 0 --result-dir=/tmp/requests

The fixed and request runs use the same four departures and 45 s cutoff.
Predict whether serving eastbound first helps everyone. In the documented
run eastbound arrival changes from 35.6 to 20.6 s, a gain of 15.0 s. The
side ambulance changes from 22.1 to 37.4 s, a loss of 15.3 s. Ordinary
cars stop for 13.6 and 14.7 s in the request case, versus zero in the fixed
case. Compare each vehicle's identity and journey, not just total grants.
Passage is defined from sampled position and arrival is the journey outcome.
The latter includes travel after the intersection, so the two times answer
different questions.

The :doc:`road studies lab </showcases/wireless/itsg5/doc/road-studies>`
provides wider road context. These local policies and scripted arrival
estimates are assumptions of the scenario. A different demand pattern can
change the outcome. The next chapter follows multiple warnings and vehicle
negotiation in :doc:`ch-cooperation`.
