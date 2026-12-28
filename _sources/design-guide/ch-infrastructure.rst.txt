17. Connecting vehicles to infrastructure
=========================================

.. figure:: figures/landscapes/infrastructure.webp
   :alt: Blue arcs show an ambulance sending a priority request as it
         approaches a red traffic light.
   :align: center
   :width: 100%

Two ambulances each submit request 7 to the same intersection.
The controller broadcasts two different answers in a single message.
How does each ambulance pick the right one?

Start with the intersection and the station that made the request.
The request number distinguishes that station's requests. The version
identifies its latest update. The lane map tells the controller which
approach the ambulance is using, and the estimated arrival helps it
decide which request to serve.

In the `corridor experiment <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/communications.md>`_,
two ambulances approach the first of two roadside controllers. Station
501 travels east and station 502 approaches from a side road. The local
controller favors the earliest estimated arrival. If the estimates tie,
the lower station ID wins.

Did the first reply grant priority?
-----------------------------------

.. include:: /showcases/automotive/communications/doc/priority-exchange.inc

Neither ambulance has a grant yet. Station 502 has a rejection.
Station 501 must wait for another status message. Switch from
milliseconds to seconds to compare that message with the traffic lights.

.. container:: message-path

   From a decision to a green light for station 501

   #. **1.200 s** The traffic manager submits a phase change.
   #. **1.300 s** The traffic snapshot shows yellow.
   #. **1.305224 s** Station 501 receives the grant during yellow.
   #. **3.300 s** The traffic snapshot shows green.

   The grant tells the ambulance that the controller accepted its
   request. To find the first green light, follow the signal in SUMO.

**Check the elapsed time.** Station 501 submits at 0.401 s and
receives the grant at 1.305224 s. The wait is 0.904224 s, or
904.224 ms. The :doc:`priority lab
</showcases/automotive/communications/doc/priority>` shows where to
find both replies in the packet capture.

Compare journeys
----------------

Use the extended INET release build and the project's SUMO dependencies.
After sourcing ``setenv``, run from ``showcases/wireless/itsg5/sumo`` using
the `intersection configurations <https://github.com/mgonzalezlopezudc/rodas/blob/main/showcases/wireless/itsg5/sumo/intersection.ini>`_.

.. code-block:: sh

   rodas --release -u Cmdenv -f intersection.ini -c DemandFixed -r 0 --result-dir=/tmp/fixed
   rodas --release -u Cmdenv -f intersection.ini -c DemandRequests -r 0 --result-dir=/tmp/requests

The fixed and request runs have the same four departures and a 45 s
cutoff. Does giving the eastbound ambulance priority help everyone?

* The eastbound ambulance arrives at 20.6 s instead of 35.6 s. It
  saves 15.0 s.
* The ambulance on the side road arrives at 37.4 s instead of 22.1 s.
  It loses 15.3 s.
* The two ordinary cars spend 13.6 and 14.7 s stopped. Neither
  stopped in the fixed run.

Match each vehicle by ID. Use sampled position to tell when it passed
the intersection. Use arrival time to measure the whole trip, including
the part after the intersection.

The :doc:`road studies lab </showcases/wireless/itsg5/doc/road-studies>`
provides wider road context. These local policies and scripted arrival
estimates are assumptions of the scenario. A different demand pattern can
change the outcome. The next chapter follows multiple warnings and vehicle
negotiation in :doc:`ch-cooperation`.
