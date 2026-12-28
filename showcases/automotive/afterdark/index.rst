RODAS after dark
================

A hand reaches for the door. A pedestrian steps out from behind a van.
Three cars round a bend. Which message changes what happens next?

.. raw:: html
   :file: gallery.html

.. container:: night-scene

   .. image:: doorknock/doc/doorknock.webp
      :class: no-scaled-link
      :alt: A hand pulls the handle of a rain-speckled car door.

   **01   /   LIN and CAN**

   :doc:`The sleeping lock <doorknock/doc/index>`

   Can a lock that takes four milliseconds to wake up beat one that is already awake?

.. container:: night-scene

   .. image:: blindspot/doc/blindspot.webp
      :class: no-scaled-link
      :alt: A white van hides a pedestrian with a red umbrella from the following car.

   **02   /   ITS-G5 and SUMO**

   :doc:`Behind the van <blindspot/doc/index>`

   Switch off the roadside sensor. Can its last observation still bring the car to a stop?

.. container:: night-scene

   .. image:: airtime/doc/airtime.webp
      :class: no-scaled-link
      :alt: Three cars travel in line along a winding coastal road.

   **03   /   Sidelink**

   :doc:`The sixth warning <airtime/doc/index>`

   Five warnings get through. What changes when the cars choose radio slots again?

.. toctree::
   :hidden:
   :maxdepth: 1

   doorknock/doc/index
   blindspot/doc/index
   airtime/doc/index

Replay or run the experiments
-----------------------------

:download:`Watch the 39-second tour <after-dark.mp4>` to see the turning
point in each experiment, or open a scene above to explore it at your own pace.

The controls step through recorded RODAS runs. They work offline in the
built manual. Each page also gives the key measurements in text and links
to the data behind the display. The night scenes are illustrations.
The three simulations run independently, with no weather or lighting model.

To regenerate all three data sets, use the :doc:`extended INET build
</README>` and the matching RODAS release library. From the RODAS root
with that INET environment active, run

.. code-block:: bash

   source setenv
   python3 showcases/automotive/afterdark/record.py

The command prints a new directory under ``out/``. It keeps each run's
log, scalars and vectors in a separate folder. Compare the three CSV files
at the top of that directory with the copies beside the chapters.
The
`showcase source <https://github.com/mgonzalezlopezudc/rodas/tree/main/showcases/automotive/afterdark>`__
includes the configurations and extraction scripts.

These are single runs with OMNeT++ 6.5.0, run 0 and seed set 0.
The two road scenes use embedded SUMO 1.25.0 with seed 42. A difference
between two settings shows what happened with those inputs. To estimate
how often it happens, you would need to vary the traffic and repeat the runs.
