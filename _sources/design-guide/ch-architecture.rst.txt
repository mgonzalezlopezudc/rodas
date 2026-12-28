16. Choosing an electronic architecture
========================================

.. figure:: figures/landscapes/architecture.webp
   :alt: A cutaway seen from above shows four controllers near the wheels wired
         to a central computer between the seats.
   :align: center
   :width: 100%

A warning can reach the same actuator through different onboard layouts.
In a **distributed** layout each function runs close to the device it
controls. A **domain** groups related functions, such as powertrain
control. A **zone** groups devices by location, even when they perform
unrelated tasks. Follow the brake command in each example. Where could
it have to wait for a processor or a transmission slot?

.. raw:: html

   <figure class="route-map" aria-label="Three paths from a received warning to the brakes">
     <p>Three paths from a received warning to the brakes</p>
     <div class="path-label">Distributed</div>
     <ol aria-label="Distributed">
       <li class="device radio">Rear radio</li>
       <li class="device canbus">CAN</li>
       <li class="device ecu">Brake ECU</li>
       <li class="device brake">Actuator</li>
     </ol>
     <div class="path-label">Domain</div>
     <ol aria-label="Domain">
       <li class="device radio">Rear radio</li>
       <li class="device canbus">CAN</li>
       <li class="device ecu">Domain ECU</li>
       <li class="device gateway">Gateway</li>
       <li>FlexRay</li>
       <li class="device brake">Actuator</li>
     </ol>
     <div class="branch">At the gateway, a second copy travels by Ethernet to the monitor.</div>
     <div class="path-label">Zonal</div>
     <ol aria-label="Zonal">
       <li class="device radio">Rear radio</li>
       <li class="device canbus">CAN</li>
       <li class="device gateway">Front zone</li>
       <li>Ethernet uplink</li>
       <li class="device ecu">Central ECU</li>
       <li>Timed Ethernet</li>
       <li class="device brake">Actuator</li>
     </ol>
     <p>The green endpoint requests a change in speed. Only one layout is active per run. A monitor can record a copy even if the actuator never gets one.</p>
   </figure>

The three runs use the same road conditions. Before looking at the
times, trace the domain path with a finger. Once you reach the gateway,
which copy would you follow to find out when the brakes respond?
The `platform source
<https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/README.md>`_
shows the complete model. The `visualizer guide
<https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/visualization.md>`_
explains how to follow the two copies.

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

The incident occurs at 898 ms. The distributed actuator responds at
899.486 ms and the domain actuator at 902.146 ms. With traffic updates
every 100 ms, predict the first lower speed sample in each run.

.. container:: message-path

   Follow the command that misses the 900 ms update

   #. **902.146 ms** The domain actuator requests the speed change.
   #. **1,000 ms** The manager submits the request at the next update.
   #. **1,100 ms** The first lower speed appears in the traffic record.

   The distributed command reaches the manager before 900 ms. Its first
   lower speed appears at 1,000 ms. A difference of just 2.660 ms at the
   actuator becomes a full 100 ms step in the speed record.

Use the :doc:`automotive platform lesson </users-guide/ch-automotive-platform>`
to distinguish the monitor's copy from the command at the actuator.
Only the actuator requests a change in speed.

**Does the later command stay in force longer?** Repeat both runs
without ``--sim-time-limit=1.2s`` and look for ``BrakeRelease``. In both
2 s logs the request ends at 1,898 ms. The warning lasts one second
from detection at 898 ms. Time spent in the network uses up some of
that second. Receiving the command later leaves less time to act.

These results depend on where the incident falls within the traffic
step. Move it to 810 ms and both layouts catch the same update. In
:doc:`ch-infrastructure`, a similar distinction matters at a junction.
Does a grant of priority mean that the light has turned green?
