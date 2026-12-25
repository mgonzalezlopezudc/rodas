RODAS Automotive Network Simulator
==================================

How long does it take a car to respond when the vehicle ahead brakes?
RODAS connects wireless communication, in-vehicle networks and SUMO traffic
simulation so you can trace the warning from the radio to the brakes.

Start with :doc:`README` to build the simulator and run a CAN example.
For a tour of the models, read the :doc:`users-guide/ch-automotive-overview`.

.. figure:: rodas-connected-traffic.svg
   :alt: Vehicles exchange messages on a bridge and a car sends a braking warning near a pedestrian crossing and a connected traffic signal.
   :align: center
   :width: 100%

.. toctree::
   :caption: Getting started
   :maxdepth: 3

   Installation and first run <README>
   Compatibility with stock INET <COMPATIBILITY>

.. toctree::
   :caption: User guide
   :maxdepth: 3

   users-guide/ch-automotive-overview
   users-guide/ch-can
   users-guide/ch-lin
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
   showcases/wireless/itsg5/highway/doc/index

.. toctree::
   :caption: Developer guide
   :maxdepth: 3

   developers-guide/ch-automotive-extensions
   developers-guide/ch-can
   developers-guide/ch-flexray
   developers-guide/ch-sumo
   developers-guide/ch-its-g5

`RODAS source code on GitHub <https://github.com/mgonzalezlopezudc/rodas>`_
