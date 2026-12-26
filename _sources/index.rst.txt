RODAS Automotive Network Simulator
==================================

The car ahead brakes and sends a wireless warning. In one RODAS
experiment, changing the layout of the following car's electronics
delays the brake command by **2.66 ms**. The first drop in speed shows
up **100 ms later**.

Where did the extra time go? :doc:`Follow the command through the car
<users-guide/ch-automotive-platform>` and see when the SUMO traffic simulator
can act on it.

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

:doc:`Build RODAS and run your first CAN example <README>`. Then use the
:doc:`network overview <users-guide/ch-automotive-overview>` to choose a
network for your own experiment. Each showcase gives you a simulation to run,
and the developer guide traces the messages through the code.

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

   showcases/automotive/communications/doc/index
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
