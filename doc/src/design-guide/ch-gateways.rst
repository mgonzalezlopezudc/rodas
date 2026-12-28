14. Building gateways
=====================

.. figure:: figures/landscapes/gateways.webp
   :alt: A technician sketches a gateway with one cable on the left and two on
         the right. Beyond the table, a road forks near a stone bridge.
   :align: center
   :width: 100%

A gateway changes where a command can travel. It can forward one accepted
CAN frame to Ethernet, update a FlexRay buffer, or do both. The FlexRay
buffer retains its latest value until a scheduled transmission. Thus the
number of slot receptions does not identify the number of distinct updates.

.. raw:: html

   <figure class="route-map" aria-label="Routing two kinds of CAN frame">
     <p>Routing two kinds of CAN frame</p>
     <div class="path-label">Identifier 0x100</div>
     <ol aria-label="Identifier 0x100">
       <li>CAN input</li>
       <li class="device gateway">Route to FlexRay</li>
       <li>Update the buffer</li>
       <li>Send in slot 3</li>
     </ol>
     <div class="path-label">Identifier 0x101</div>
     <ol aria-label="Identifier 0x101">
       <li>CAN input</li>
       <li class="device gateway">Route to Ethernet</li>
       <li>Queue for output</li>
       <li>Send a packet</li>
     </ol>
     <p>These are the two rules in Routes. Follow a single row for each valid input. A different configuration can select both outputs for one identifier.</p>
   </figure>

The `routing table <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/gateway/routing.ini>`_
routes ID ``0x100`` to slot 3 and ``0x101`` to Ethernet. In Routes,
Ethernet receives the two ``0x101`` payloads at 2.24076 and 52.24076 ms.
The two valid ``0x100`` updates go to FlexRay. An unmapped ID and a
six-byte frame are rejected. The output selection explains the two Ethernet
packets without assuming that two valid updates were lost.

Now let the gateway forward each accepted frame to both outputs.
The figure switches from the routing rules above to the
`timing examples <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/gateway/README.md>`_.
How much time does the Ethernet gate add to the first delivery?

.. figure:: /experiments/gateway/timing.png
   :width: 100%
   :alt: Gateway timing on CAN, Ethernet and FlexRay

   These are separate runs of the gateway example. In ``General``, the
   first frame reaches Ethernet 224.76 µs after release. In ``TimeAware``,
   it waits for the gate and arrives after 506.76 µs. The difference is
   282 µs. In panel B, ``Outage`` drops the arrivals at 75, 85 and 95 ms.
   The gateway accepts the next one at 105 ms. Notice how often slot 3
   carries a value between two accepted inputs.

Queue a burst
-------------

With stock INET and a release build, source ``setenv`` at the root and run
from ``examples/automotive/gateway``. The run uses no live traffic or display.

.. code-block:: sh

   rodas --release -u Cmdenv -f routing.ini -c Routes -r 0 --result-dir=/tmp/routes
   rodas --release -u Cmdenv -f routing.ini -c GatewayQueue -r 0 --result-dir=/tmp/queue

In ``GatewayQueue`` four frames arrive 1 ms apart. Service takes 3 ms.
The gateway has room for two frames, **including the one in service**.
Which frame will it drop?

* At 50.218 ms frame 1 starts service. At 51.218 ms frame 2 takes
  the only waiting place.
* At 52.218 ms both places are occupied. The gateway drops frame 3.
* At 53.218 ms two events coincide. The gateway completes frame 1
  first, so frame 2 starts service and frame 4 can join the queue.

Look for three completions at 53.218, 56.218 and 59.218 ms. Check the
forwarded and overflow counts, residence times and Ethernet bytes.
The
`worked routing example <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/gateway/routing.md>`_
provides the exact settings and a serial-number check.

For a second prediction, suppose updates A and B write the same FlexRay
buffer before its next slot. B survives at that opportunity if there is no
later write. Ethernet can still send both when both select Ethernet. Actual
slot timing and startup matter. The `cycle study
<https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/gateway/cycles.md>`_
compares 2.5, 5 and 10 ms cycles and shows that a peer joining late can miss
early values. Use a sequence number and payload capture to establish identity.
The :doc:`FlexRay workload lab </showcases/flexray/workloads/doc/index>`
explores buffer updates. Next, place processing before the gateway in
:doc:`ch-scheduling`.
