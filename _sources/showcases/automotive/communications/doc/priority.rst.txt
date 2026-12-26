When is priority granted?
=========================

Two ambulances ask for incompatible movements at intersection 42.
Both use request ID 7. The controller distinguishes them by requester
and intersection. The echoed request version tells each ambulance
whether a status applies to its current request.

.. figure:: media/priority.svg
   :width: 100%
   :alt: Stations 501 and 502 request priority. A single status reports processing and rejection. Station 501 receives a grant after yellow begins.

   First intersection in ``Requests``, run 0. The arrows show the
   decisions for each requester. The two initial decisions travel in
   one broadcast. Times are rounded to the nearest millisecond.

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

In phase 3, compare ``Requests`` with ``RequestLost``. Suppressing
the first controller's final status leaves the phase change visible.
The vehicle still has no grant from that controller. Check intersection
IDs when reading the log because the second controller can still grant
the downstream request.

The earliest estimated arrival wins, with ties broken by station ID.
This local rule has a cost. In the 45 s demand comparison the eastbound
ambulance reaches its destination at 20.6 s with requests and at 35.6 s
with fixed signals. The side-road ambulance arrives at 37.4 s and 22.1 s
respectively. Both vehicles finish under both policies.
