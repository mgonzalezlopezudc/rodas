When is priority granted?
=========================

Two ambulances approach intersection 42 from conflicting directions.
Each asks the traffic controller to favor its path through the
junction. This is a **signal priority request**. Both drivers would
like a green light, but the controller cannot serve the two paths at
the same time.

To rerun phase 3, use the :doc:`extended INET release build </COMPATIBILITY>`
and SUMO. Follow the :doc:`lab setup <index>` to locate the two trip logs.

Both requests carry ID 7. To tell them apart, read the requester
and intersection as well as the request ID. The controller also
echoes the version so each ambulance can recognize a reply to its
current request.

.. include:: priority-exchange.inc

Station 501 still needs a second reply. To find the grant, first
locate the broadcast that put its request on hold.

Open the :download:`eastbound capture <media/request.pcapng>` and
:download:`controller capture <media/priority.pcapng>` from
``RequestCapture``. Use Wireshark's ``btpb.dstport == 2007 || btpb.dstport == 2008`` display filter
to find the signal request and status messages.

#. Frame 1 at station 501 requests priority. Compare its station ID
   and sequence number with the requester entries in controller frame 6.
#. Controller frame 6 reports *processing* for 501 and *rejected* for
   502. The first reply reaches 501 after 4.224 ms.
#. The controller submits the phase change at 1.2 s. The 1.3 s SUMO
   snapshot shows yellow. Controller frame 21 reports *granted* for
   501. The first matching grant arrives 904.224 ms after submission
   of the original request. The first observed eastbound green is at 3.3 s.

**Check the time origin.** The log starts the eastbound request at
401.000 ms. The capture records frame 1 at 401.200 ms and controller
frame 6 at 405.224 ms. Subtracting the capture timestamps gives
4.024 ms. Measuring from submission includes the first 0.200 ms and
gives 4.224 ms. The same reply took 3.224 ms from the side-road
submission, which came 1 ms later.

.. admonition:: Exercise · A missing grant

   In ``RequestLost`` the lights still change. The ambulance log
   also contains a grant. Is that enough to conclude that the first
   controller reached the ambulance?

   **Match the intersection.** Phase 3 suppresses the first
   controller's final status in ``RequestLost``. The second controller
   can still grant the downstream request. Compare the intersection
   and requester in each status with ``Requests`` before attributing
   a grant to the first controller.

The controller serves the earliest estimated arrival and breaks ties
by station ID. To evaluate the policy, follow both ambulances through
the 45 s demand comparison. The eastbound ambulance arrives at 20.6 s
with requests and 35.6 s with fixed signals, a saving of 15.0 s.
The side-road ambulance arrives at 37.4 s and 22.1 s respectively,
a cost of 15.3 s. Both finish under both policies. This pair of trips
tells us who gained and who waited under this demand pattern.

The next scheduling decision happens inside the car. A switch
:doc:`reserves a window for a wheel sensor <ethernet>`. How early
must that window open?
