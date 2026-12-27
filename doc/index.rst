RODAS Automotive Network Simulator
==================================

The car in front brakes. A warning travels by radio to a following
car, where a computer sends a command to the brakes. In one experiment,
changing the layout of the following car's electronics delays that
command by **2.66 ms**. The first drop in speed comes **100 ms later**. How can
both measurements be right?

.. figure:: rodas-coast-day.webp
   :figclass: only-light
   :alt: On a coastal road, the yellow car brakes at a red light. Blue arcs show radio links to the signal and the following car, where a line connects the controllers to the brakes.
   :align: center
   :width: 100%

.. figure:: rodas-coast-night.webp
   :figclass: only-dark
   :alt: On a coastal road at night, the yellow car brakes at a red light. Blue arcs show radio links to the signal and the following car, where a line connects the controllers to the brakes.
   :align: center
   :width: 100%

Start with :doc:`the journey of a warning <users-guide/ch-automotive-overview>`.
Trace it through a vehicle, try a different design and measure the effect
on the road. Then follow an event into the simulator and decide how much
the evidence supports. If you already know the networks, go straight to
:doc:`the timing experiment <users-guide/ch-automotive-platform>`.

:doc:`How to use this book <reference/preface>` offers three starting points.
Read the worked examples on paper, :doc:`run the first CAN example <README>`
with stock INET or :doc:`prepare extended INET <COMPATIBILITY>` for the
radio comparisons. To follow one protocol across the book, choose a
:doc:`topic <reference/topics>`.

Choose a first experiment
-------------------------

* **Inside a car** — Watch four controllers compete for a
  :doc:`shared bus <showcases/can/arbitration/doc/index>`, then see how
  :doc:`a scheduled slot <showcases/flexray/workloads/doc/index>` changes
  the time a sample spends waiting.
* **Between vehicles** — Follow :doc:`one warning across three radio hops
  <showcases/wireless/itsg5/doc/denm>`. Compare the stations that relay
  the warning with those that act on it.
* **On the road** — See when a :doc:`traffic signal advisory
  <showcases/mobility/sumo/doc/index>` first changes a car's speed.
  The :doc:`motorway study <showcases/wireless/itsg5/highway/doc/index>`
  combines traffic, radio coverage and driver response.
* **At a crossing** — Replay :doc:`a right turn in Salzburg
  <showcases/wireless/itsg5/salzburg/doc/index>`, then compare a rider's
  direct ITS-G5 reports with a roadside warning. Follow both paths to the brakes.

.. toctree::
   :caption: Getting started
   :maxdepth: 3

   reference/preface
   Installation and first run <README>
   Choosing an INET build <COMPATIBILITY>

.. toctree::
   :caption: I. Inside the vehicle
   :maxdepth: 3

   1. From a warning to the brakes <users-guide/ch-automotive-overview>
   2. Polling a door switch with LIN <users-guide/ch-lin>
   3. Competing for the CAN bus <users-guide/ch-can>
   4. Measuring a frame’s delay <users-guide/ch-reading-results>
   5. Reserving time with FlexRay <users-guide/ch-flexray>
   6. Sharing an Ethernet backbone <users-guide/ch-automotive-ethernet>
   7. Finding a service with SOME/IP <users-guide/ch-someip>
   8. Following the brake command <users-guide/ch-automotive-platform>

.. toctree::
   :caption: II. On the road
   :maxdepth: 3

   9. When SUMO changes the speed <users-guide/ch-sumo>
   10. Reaching other cars with ITS-G5 <users-guide/ch-its-g5>
   11. Measuring the effect on traffic <users-guide/ch-cooperative-driving>

.. toctree::
   :caption: III. Experiments in automotive communications
   :maxdepth: 4

   showcases/automotive/communications/doc/index
   showcases/can/index
   showcases/flexray/index
   showcases/mobility/sumo/doc/index
   showcases/wireless/itsg5/doc/index
   showcases/wireless/itsg5/salzburg/doc/index
   showcases/wireless/itsg5/highway/doc/index

.. toctree::
   :caption: IV. Designing connected vehicles
   :maxdepth: 3

   design-guide/ch-signals
   design-guide/ch-descriptions
   design-guide/ch-gateways
   design-guide/ch-scheduling
   design-guide/ch-architecture
   design-guide/ch-infrastructure
   design-guide/ch-cooperation
   design-guide/ch-failures

.. toctree::
   :caption: V. From simulations to research
   :maxdepth: 3

   research-guide/ch-experiment
   research-guide/ch-phase
   research-guide/ch-distance
   research-guide/ch-contention
   research-guide/ch-adaptation
   research-guide/ch-urgency
   research-guide/ch-deadlines
   research-guide/ch-reproduction

.. toctree::
   :caption: VI. Inside the simulator
   :maxdepth: 3

   28. Translating a protocol into a model <developers-guide/ch-modeling>
   29. CAN and ISO-TP <developers-guide/ch-can>
   30. FlexRay <developers-guide/ch-flexray>
   31. Gateways, processors and services <developers-guide/ch-automotive-extensions>
   32. Coupling traffic and network events <developers-guide/ch-sumo>
   33. Vehicular radio services <developers-guide/ch-its-g5>

.. toctree::
   :caption: VII. Can we trust the simulation?
   :maxdepth: 3

   verification-guide/ch-correctness
   verification-guide/ch-requirements
   36. How RODAS verifies its models <developers-guide/ch-test-management>
   verification-guide/ch-blind-spots
   verification-guide/ch-boundaries
   verification-guide/ch-fidelity
   verification-guide/ch-limits
   verification-guide/ch-review

.. toctree::
   :caption: Appendices
   :maxdepth: 2

   reference/topics
   reference/glossary
   reference/configurations
   reference/sources

API reference
-------------

* Open `NED and message types <ned/index.html>`_ to look up a module's
  parameters, connections (gates), signals and recorded statistics.
  NED is the language OMNeT++ uses to describe the network.
* Open `C++ classes and files <cpp/index.html>`_ to find the methods that
  handle events, update state and encode messages.

`RODAS source code on GitHub <https://github.com/mgonzalezlopezudc/rodas>`_
