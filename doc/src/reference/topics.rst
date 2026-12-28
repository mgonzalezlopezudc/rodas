Follow a topic through the book
================================

Each route starts with a prediction. Follow the links in order to find
a measurement, the code that produces it and a way to challenge the
result. If you arrived from a search, start at the question closest
to your observation.

LIN · When does a switch get a turn?
-------------------------------------

1. :doc:`Predict the next poll </users-guide/ch-lin>` and
   :doc:`decode a signal </design-guide/ch-signals>`.
2. :doc:`Wake the door lock </showcases/automotive/afterdark/doorknock/doc/index>`.
   The handle sends its request over LIN. Why does the controller
   then wait for the lock to announce that it is ready on CAN?
3. :doc:`Compare the two schedules </design-guide/ch-descriptions>`
   and check which response disappears when a device falls silent.
4. :doc:`Trace a slot in the controller </developers-guide/ch-automotive-extensions>`.
   Look for the header even when there is no response.

CAN · Where did the frame go?
-----------------------------

1. :doc:`Predict arbitration </users-guide/ch-can>` and :doc:`separate
   queueing from service </users-guide/ch-reading-results>`.
2. :doc:`Read the bus trace </showcases/can/index>` and
   :doc:`compare receiver filters </showcases/can/filtering/doc/index>`.
   Then :doc:`disconnect the trailer </showcases/automotive/trailer/doc/index>`.
   Can both listeners receive the same frames and still lack a complete record?
3. :doc:`Route a command </design-guide/ch-gateways>` and
   :doc:`change the incident time </research-guide/ch-phase>`.
4. :doc:`Locate the controller decision </developers-guide/ch-can>`.
   :doc:`Predict the ACK </verification-guide/ch-requirements>`,
   :doc:`inspect the test </developers-guide/ch-test-management>` and
   :doc:`remove a probe on paper </verification-guide/ch-blind-spots>`.

FlexRay · Which value caught the slot?
--------------------------------------

1. :doc:`Reserve transmission time </users-guide/ch-flexray>` and
   :doc:`track the sample version </showcases/flexray/workloads/doc/index>`.
2. :doc:`Import a schedule </design-guide/ch-descriptions>` and
   :doc:`compare vehicle layouts </design-guide/ch-architecture>`.
3. :doc:`Find the assembly event </developers-guide/ch-flexray>` and
   :doc:`test the boundary </verification-guide/ch-boundaries>`.
   :doc:`Calculate the nominal cycle </verification-guide/ch-fidelity>`.

Ethernet and services · Can the client use the data?
-----------------------------------------------------

1. :doc:`Trace an Ethernet frame </users-guide/ch-automotive-ethernet>`
   and :doc:`find the service </users-guide/ch-someip>`.
2. :doc:`Measure late wheel samples </showcases/automotive/communications/doc/ethernet>`
   and :doc:`interrupt clock recovery </showcases/automotive/communications/doc/timing>`.
3. :doc:`Separate offers from replies </design-guide/ch-failures>`.
   :doc:`Trace the gateway </developers-guide/ch-automotive-extensions>`
   and :doc:`test a simpler delay model </verification-guide/ch-limits>`.

SUMO · When could motion change?
--------------------------------

1. :doc:`Follow the actuator </users-guide/ch-automotive-platform>` and
   :doc:`locate the next update </users-guide/ch-sumo>`.
2. :doc:`Move a roadworks warning by 20 ms </showcases/automotive/roadworks/doc/index>`.
   Which traffic update changes first? At a :doc:`merge
   </showcases/automotive/merge/doc/index>`, check which car crosses first.
3. :doc:`Try a traffic advisory </showcases/mobility/sumo/doc/index>`
   and :doc:`compare two ambulances </design-guide/ch-infrastructure>`.
4. :doc:`Vary the step </research-guide/ch-phase>` and
   :doc:`calculate clearance </research-guide/ch-distance>`.
   :doc:`Check event order </developers-guide/ch-sumo>` and
   :doc:`choose a control </verification-guide/ch-review>`.

ITS-G5 · Who acted on the warning?
-----------------------------------

1. :doc:`Meet the radio services </users-guide/ch-its-g5>` and
   :doc:`isolate the traffic effect </users-guide/ch-cooperative-driving>`.
   In :doc:`Behind the van </showcases/automotive/afterdark/blindspot/doc/index>`,
   can a car still brake after the roadside sensor stops reporting?
2. :doc:`Follow a relay </showcases/wireless/itsg5/doc/denm>` and
   :doc:`cancel one of two events </design-guide/ch-cooperation>`.
3. :doc:`Investigate losses </research-guide/ch-contention>` and
   :doc:`change the spacing </research-guide/ch-adaptation>`.
4. :doc:`Identify the service and packet </developers-guide/ch-its-g5>`
   and :doc:`compare a peer implementation </verification-guide/ch-fidelity>`.

For a different way to share the radio channel, try :doc:`The sixth
warning </showcases/automotive/afterdark/airtime/doc/index>`. This
sidelink model lets two cars choose the same time and frequency.
Check both choices before you explain a missing warning.

On any route, use the :doc:`glossary` for unfamiliar terms,
:doc:`configurations` to find a run and :doc:`sources` to check the evidence.
