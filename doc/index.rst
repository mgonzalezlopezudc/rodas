RODAS Automotive Network Simulator
==================================

How long does it take a car to respond when the vehicle ahead brakes?
RODAS connects wireless communication, in-vehicle networks and SUMO traffic
simulation so you can trace the warning from the radio to the brakes.

Start with :doc:`README` to build the simulator and run a CAN example.
Read the :doc:`users-guide/ch-automotive-overview` to choose a network for
a particular job. Each showcase pairs a question with a simulation you can
run. The developer guide follows messages through the code.

.. figure:: rodas-connected-traffic.svg
   :alt: Vehicles exchange messages on a bridge and a car sends a braking warning near a pedestrian crossing and a connected traffic signal.
   :align: center
   :width: 100%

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

   Installation and first run <README>
   Choosing an INET build <COMPATIBILITY>
   users-guide/ch-reading-results

.. toctree::
   :caption: User guide
   :maxdepth: 3

   users-guide/ch-automotive-overview
   users-guide/ch-lin
   users-guide/ch-can
   users-guide/ch-flexray
   users-guide/ch-automotive-ethernet
   users-guide/ch-someip
   users-guide/ch-automotive-platform
   users-guide/ch-sumo
   users-guide/ch-its-g5
   users-guide/ch-cooperative-driving

.. toctree::
   :caption: Showcases
   :maxdepth: 4

   showcases/can/index
   showcases/flexray/index
   showcases/mobility/sumo/doc/index
   showcases/wireless/itsg5/doc/index
   showcases/wireless/itsg5/salzburg/doc/index
   showcases/wireless/itsg5/highway/doc/index

.. toctree::
   :caption: Developer guide
   :maxdepth: 3

   developers-guide/ch-automotive-extensions
   developers-guide/ch-can
   developers-guide/ch-flexray
   developers-guide/ch-sumo
   developers-guide/ch-its-g5
   developers-guide/ch-test-management

API reference
-------------

* Open `NED and message types <ned/index.html>`_ to look up a module's
  parameters, connections (gates), signals and recorded statistics.
  NED is the language OMNeT++ uses to describe the network.
* Open `C++ classes and files <cpp/index.html>`_ to find the methods that
  handle events, update state and encode messages.

`RODAS source code on GitHub <https://github.com/mgonzalezlopezudc/rodas>`_
