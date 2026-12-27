16. Choosing an electronic architecture
========================================

.. figure:: figures/landscapes/architecture.webp
   :alt: A cutaway seen from above shows four controllers near the wheels wired
         to a central computer between the seats.
   :align: center
   :width: 100%

A warning can reach the same actuator through different onboard layouts.
The choice changes which link, processor and scheduled opportunity the
command must traverse. Use one legend for all three paths below.

.. code-block:: text

   R = rear radio   C = CAN   P = processor   G = gateway
   F = FlexRay      E = Ethernet             A = actuator   M = monitor

   Distributed  R -> C -> P -> A
   Domain       R -> C -> P -> G -> F -> A
                                \-> E -> M
   Zonal        R -> C -> front zone -> E -> P -> gated E -> A

The domain monitor is a separate mirror branch. A monitor receipt does not
prove the actuator received the FlexRay slot. The `platform source
<https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/README.md>`_
shows the complete model and `visualizer guide
<https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/visualization.md>`_
explains how to follow packet copies. These are three configurations of the
platform network with shared road conditions, not three physical production
vehicles.

.. figure:: /users-guide/figures/automotive_brake_update_timing.svg
   :alt: Actuator arrivals straddle a traffic update in the late comparison

   The 900 ms boundary separates the actuator arrivals. The next speed
   observation occurs one step later in the domain case.

Predict the first divergence
----------------------------

Use the extended INET build and SUMO support described by the project
compatibility instructions. Source ``setenv`` with ``INET_ROOT`` pointing to
the extended tree. From ``examples/automotive/platform`` run the `late
configurations <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/omnetpp.ini>`_.

.. code-block:: sh

   rodas --release -u Cmdenv -c DistributedLate -r 0 --sim-time-limit=1.2s --result-dir=/tmp/distributed
   rodas --release -u Cmdenv -c DomainLate -r 0 --sim-time-limit=1.2s --result-dir=/tmp/domain

The incident is at 898 ms. The documented actuator times are 899.486 ms
for distributed and 902.146 ms for domain. The 900 ms traffic update lies
between them. Predict the first lower speed sample with 100 ms traffic
steps. It is 1.000 s for distributed and 1.100 s for domain. The difference
is one traffic step even though the actuator difference is only 2.660 ms.
Inspect the actuator event and sampled speed separately. A visualized domain
run shows the mirror and actuator branches, as in the
:doc:`automotive platform lesson </users-guide/ch-automotive-platform>`.

Keep the 1.2 s observation window for this comparison. With the
extended build used here, both longer runs stopped at 1.898 s when
``BrakeCanApp`` encountered a null component at warning expiry.

These timings depend on this event phase, scheduling and traffic step. They
do not rank architectures generally. Draw the three paths and mark the
first point that differs before attributing the result to a bus. Continue
to the roadside in :doc:`ch-infrastructure`.
