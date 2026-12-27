A Coruña in 3D
==============

A camera cannot see the red car, yet a receiver across Praza de
Pontevedra hears its position report. Later the camera sees the car
while that receiver goes quiet. Trace the two sight lines to understand
why the pictures and the reception counts can differ.

The video needs no installation. To drive the scene yourself, use SUMO,
Qtenv and an :doc:`extended INET release build </COMPATIBILITY>` with
OpenSceneGraph enabled.

The :doc:`map study <../../acoruna/doc/index>` counted deliveries and
related them to building footprints. This lesson revisits the same trip
from cameras at street level and above the square. A camera is an observer
with its own position. Its line of sight can differ from the radio path
between the car and a receiver.

Follow one car as it broadcasts Cooperative Awareness Messages (CAMs)
over ITS-G5. A **teal arc** marks a recent delivery to bus stop **186**
on the square. An **orange arc** marks one to stop **526** on Rúa Juana
de Vega. Watch the counts as the car rounds each bend.

.. figure:: media/acoruna-3d.mp4
   :class: controls no-scaled-link
   :width: 100%
   :alt: The red car emerges from behind a building as reception stops. The teal arc returns across the square. Both stops hear the turn, then only stop 526 continues to receive.

   **Watch twice.** First follow the car. Then watch which counters
   increase while two arcs are visible. The video slows and pauses
   three Qtenv views of the same trip. The clock shows simulation time.
   The counts come from the recorded transmissions and receptions.

Choose a view in Qtenv
----------------------

Use the :doc:`release build </README>` with Qtenv and OpenSceneGraph
(OSG) enabled in OMNeT++ and OSG enabled in :doc:`INET </COMPATIBILITY>`.
The scenery is included. Start at the RODAS repository root.

.. code-block:: sh

   cd showcases/wireless/itsg5/acoruna3d
   rodas --release -u Qtenv -c Buildings-3D-Bend -r 0

Select **3D** in the network inspector and use **Run Until** in
**Express** mode to reach each absolute time below. While paused, select
the network diagram icon beside **3D** to inspect the counters.
**Issued** counts reports submitted by the car. Every submission went
on air in this run, so that count matches **Sent** in the video.
**Received** counts reports accepted separately at each stop.

Switch between the network diagram and 3D view while paused to inspect
the same traffic state and its counters. To start from another camera
position, replace the configuration after ``-c``.

.. list-table::
   :header-rows: 1

   * - Camera
     - Run until
     - Where to look
   * - ``Buildings-3D-Bend``
     - 10.3 and 11.6 s
     - The low gray roof at the western bend
   * - ``Buildings-3D``
     - 18 s
     - From the gardens, follow the car from right to left
   * - ``Buildings-3D-Corner``
     - 30.5 s
     - The orange sign on Juana de Vega
   * - ``Buildings-3D-Both``
     - 32 and 32.3 s
     - Both receivers, with 186 on the right

Why can the camera see a car the receiver misses?
-------------------------------------------------

At **10.3 s**, follow the teal arc to the right until it disappears
behind the roof. Continue to **11.6 s**. Once you can see the car, trace
a straight line back to stop 186, off the left edge of the picture.

.. raw:: html

   <style>
   .coruna-pair {display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%, 17rem),1fr)); gap:1rem}
   .coruna-pair figure {margin:0; min-width:0}
   .coruna-pair figcaption {text-align:left}
   </style>

.. container:: coruna-pair

   .. figure:: media/hidden-car.png
      :alt: A teal arc disappears behind the tall building in the foreground on the right.

      **10.3 s.** The car is behind the red roof. Stop 186 has heard
      21 of the 24 reports issued, including the latest one.

   .. figure:: media/hidden-path.png
      :alt: The car is visible to the right of the long gray roof. No arc remains.

      **11.6 s.** The car has issued 33 reports. Stop 186 still has
      21 and stop 526 still has zero.

.. admonition:: Exercise · Follow the right sight line

   At 11.6 s the camera sees the car. Must stop 186 receive its report?

   No. The relevant straight line joins the two antennas. A building
   outside the camera-to-car line can still block that radio path in
   this model.

At the first pause the foreground building blocks the camera. At the
second, **Praza de Pontevedra 24** blocks the radio path instead. Its
gray roof looks low from above, but the modeled antennas are only 1.5 m
above the ground. Switch to the map and trace the straight line from
the car to stop 186 at that height. It cuts through the building.

Predict what will happen when the car clears the far side. At **13.3 s**
the count at 186 reaches 22. Three seconds elapsed between receptions.
To test the explanation, :ref:`remove just number 24 <acoruna-comparison>`
in the map study. All 15 reports missed during that gap reach stop 186.

Did both stops hear the latest report?
--------------------------------------

.. figure:: media/juana-de-vega.png
   :width: 88%
   :align: center
   :alt: A red car begins turning onto Juana de Vega. The orange arc ends at the mast marked 526. The teal arc leads back to the square.

   **30.5 s, looking down Juana de Vega.** Both stops heard the report
   sent at 30.484 s. Watch the corner of the building on the right as
   the car drives away from the square.

Now use ``Buildings-3D-Both``. Pause at **32 s** and **32.3 s**.
Only one new CAM goes out. Which receiver accepted it?

.. list-table::
   :header-rows: 1

   * - Run until
     - Issued
     - Received at 186
     - Received at 526
   * - 32 s
     - 122
     - 104
     - 19
   * - 32.3 s
     - 123
     - 104
     - 20

The arcs persist briefly to make a fast exchange visible. Two arcs
may therefore refer to different packets. Compare the increments
of both counters between pauses.

**Only 526 gained a report.** Each arc follows the moving car for
600 ms after its reception. At the later pause the teal arc still
represents the 31.984 s CAM, while the orange arc represents the
32.184 s CAM. A display curve can pass over a roof because it joins the
displayed models for readability. INET evaluates the straight antenna
path at the time of transmission.

Try shortening the lifetime of the 3D arcs. Pause the new run at
**32.3 s** and compare it with the first.

.. code-block:: sh

   rodas --release -u Qtenv -c Buildings-3D-Both -r 0 \
       '--*.deliveries3d[*].fadeOutTime=200ms'

.. container:: coruna-pair

   .. figure:: media/two-arcs.png
      :alt: Two arcs still connect the car to the stops at 32.3 seconds.

      **600 ms.** The last reception at 186 is about 0.3 s old.
      Its teal arc is still visible.

   .. figure:: media/one-arc.png
      :alt: The identical scene at 32.3 seconds shows just the orange arc to 526.

      **200 ms.** Only the orange arc remains. Both reception counts
      are unchanged.

A short fade makes an old delivery less likely to be mistaken for a
new one, but can leave the screen blank even between successful
deliveries. Before counting a miss, check that a report was issued.
For the whole trip, compare the two rows of the :ref:`delivery map
<acoruna-delivery>`. The stops heard 19 reports in common, so removing
the overlap gives 104 + 56 − 19 = **141 distinct CAMs** out of 159.

What does the 3D scene add to the model?
----------------------------------------

:download:`ItsG5CorunaOsg.ned <../ItsG5CorunaOsg.ned>` extends the
:doc:`original A Coruña network <../../acoruna/doc/index>`.
:download:`omnetpp.ini <../omnetpp.ini>` inherits its ``Buildings``
configuration. SUMO moves the car. INET's ``IdealObstacleLoss`` blocks
a direct path that intersects any of the 112 building volumes.
The visualizers use the packet tree ID, an identifier shared by a
message and its copies, to match each reception to the original CAM.
Moving the camera or hiding an arc leaves those events unchanged.

The streets and building outlines come from the radio study’s map, and
the bus stop coordinates come from the municipal stop layer. The radios
are hypothetical. Facades, roof details and mast heights are illustrative.
Trees, street furniture and visual shadows do not affect reception. The
scene helps explain the simulated experiment, while a street coverage
prediction would require measurements.

Rebuild the scenery
-------------------

From ``acoruna3d``, run ``python3 build_scenery.py`` with Shapely 2.1
or later, a C++17 compiler and the OpenSceneGraph development libraries.
It combines the original ``coruna.net.xml`` and ``buildings.xml`` with
``garden.json`` and writes ``images/3d/automotive/coruna.osgb``.
To refresh the garden and street furniture too, install pyproj and run
``python3 build_scenery.py --osm square.osm`` with the original
:doc:`map extract <../../acoruna/doc/index>`.

Map data © `OpenStreetMap contributors
<https://www.openstreetmap.org/copyright>`__. The derived database
``garden.json`` is available under the `Open Database License 1.0
<https://opendatacommons.org/licenses/odbl/1-0/>`__. Stop locations
come from Cía. de Tranvías and Concello da Coruña via the
`municipal bus stop layer
<https://ide.coruna.gal/server/rest/services/Publica/MOV_MOVILIDAD/FeatureServer/0>`__.

Use the `capture and map instructions <https://github.com/mgonzalezlopezudc/rodas/blob/main/showcases/wireless/itsg5/acoruna3d/doc/media/README.md>`_
to reproduce the scene.

Continue to :doc:`Salzburg <../../salzburg/doc/index>` for a different
road encounter. There the central question is how a reported risk can
lead to an onboard braking request.
