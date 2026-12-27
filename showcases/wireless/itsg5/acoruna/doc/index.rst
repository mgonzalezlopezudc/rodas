Around the corner in A Coruña
=============================

A roadside receiver hears a car **157 m away**, then misses its report
nine seconds later when the car is only **93 m away**. Distance alone
does not explain that observation in this model. Trace the paths past
the buildings and test whether a second receiver fills the gap.

The reference trip uses the :doc:`extended INET release build
</COMPATIBILITY>` with SUMO. You can compare the two reception traces
without a 3D display.

The earlier small-road studies made it possible to count each hop. Here
a real street layout introduces buildings and corners. Think of a
following car or roadside listener trying to maintain a current estimate
of another vehicle’s position. An old report may have arrived quickly
and still be too old for the present situation.

Follow one car from Avenida de Rubine across Praza de Pontevedra and
down Rúa Juana de Vega. It broadcasts its position, speed and heading
in Cooperative Awareness Messages (CAMs) over ITS-G5. Two receivers
listen independently, one at bus stop **186** on the square and one
at **526** on Juana de Vega, about 60 m apart. The streets and stop
locations come from A Coruña. The radios and the trip are hypothetical.

To see the same trip from the street and above the gardens, watch
:doc:`A Coruña in 3D <../../acoruna3d/doc/index>`.

Watch the counters
------------------

With the :doc:`release build </README>` active, start at the RODAS
repository root. The map is included and SUMO runs inside OMNeT++.

.. code-block:: sh

   cd showcases/wireless/itsg5/acoruna
   rodas --release -u Qtenv -c Buildings -r 0

Use **Run Until** in **Express** mode and enter each time below as an
absolute simulation time. Continue the same run between pauses. Each
pause provides a snapshot of a cumulative process, so subtract an earlier
counter from a later one to find what happened in the interval. The
figures and recorded counts let you follow the exercise without Qtenv.

* **Issued** counts reports the car submits for transmission. Both
  panels show the same sender. A ring marks each submission.
* **Received** counts reports accepted by the CAM service at that
  particular stop. Watch how much each counter changes between pauses.
* **Last delay** measures the time from submission to acceptance for
  the last report that got through. Watch what happens to this value
  when the next report goes missing.

Why does reception stop as the car gets closer?
-----------------------------------------------

Pause at **3 s**. Find the car on Avenida de Rubine and trace a straight
line to stop 186. Now follow it into the bend at the western end of the
square. At **10.3 s**, note the counters. Before continuing to **11.6 s**,
predict which ones will increase.

.. list-table::
   :header-rows: 1

   * - Run until
     - Issued
     - Received at 186
     - Received at 526
   * - 3 s
     - 4
     - 1
     - 0
   * - 10.3 s
     - 24
     - 21
     - 0
   * - 11.6 s
     - 33
     - 21
     - 0
   * - 13.3 s
     - 40
     - 22
     - 0

Subtract the counters at the two pauses. The car issued **nine more
reports**, while neither receiver accepted another. To investigate the
gap, compare the fourth dot from the left on the map with the dot at
the start of the dashed line. Trace the line to stop 186 in each case
and identify the building footprint in its way.

.. _acoruna-delivery:

.. figure:: media/delivery.png
   :alt: Stop 186 hears the approach except for the first three reports and a gap behind number 24. Both sites hear the car at the eastern corner. Only 526 hears it down Juana de Vega.

   Dots mark transmissions and diamonds mark receivers. Read the two
   strips vertically to compare the same CAM at both stops. Colored
   ticks mean reception, gray ticks mean a miss. Between ticks the car
   sent no CAM.

The fourth transmission at 2.584 s has a clear 157 m path to stop 186.
At 11.584 s the path is shorter, at 93 m, but crosses the yellow
footprint of `Praza de Pontevedra 24
<https://www.openstreetmap.org/way/761852918>`__. In **Buildings**,
INET’s ``IdealObstacleLoss`` treats any building intersection with the
straight line between antennas as a complete blockage. The shorter path
therefore does not restore this reception.

Test that explanation by removing just number 24. If it causes the bend
gap, stop 186 should gain reports there while the first three misses on
Avenida de Rubine remain. The :ref:`comparison run <acoruna-comparison>`
shows that pattern. Stop 186 gains **15 CAMs** between 10.38 and 13.09 s.
Stop 526 gains none, since other buildings still obstruct its paths.

How old is the last update?
---------------------------

At **11.6 s**, stop 186 still shows **0.208 ms** for the last delay.
How long has it been since the receiver heard the car? Continue to
**13.3 s**. The count at 186 finally rises from 21 to 22.

.. figure:: media/update-gap.svg
   :alt: Stop 186 accepts a report at 10.285 seconds and the next at 13.285 seconds. Both sites miss all 15 transmissions in between.

   The circles mark the two reports that reached stop 186, labeled
   with their reception times. Each bar marks a missed transmission.

Transmission delay measures how long a delivered report took to arrive.
Update age measures how long ago the latest report was received.

.. admonition:: Exercise · Delay and age

   The latest report arrived at 10.285 s after a 0.208 ms transmission
   delay. How old is it at 11.6 s, and does a missed report change the
   displayed delay?

   Its age is about **1.3 s**. The displayed delay remains 0.208 ms
   because no new delivery has replaced it. The next reception is at
   13.285 s, **three seconds** after the previous one. By then the car
   has moved **25 m** from that last reported position.

Subtract successive reception times to measure how long a tracker must
work without a new observation.

Do two arrows mean both stops heard the same report?
----------------------------------------------------

Pause at **30 s**, as the car turns onto Juana de Vega. Both receivers
heard the latest CAM. Look at where the arrows end and read both
panels before advancing.

.. figure:: media/at-the-turn.png
   :alt: Qtenv at 30 seconds. Two arrows leave the car. Of 106 reports issued, stop 186 has received 88 and stop 526 has received 3.

   Each arrow shows a recent delivery to one stop. The curves keep
   the arrows apart on screen. Trace a straight line from the car to
   each stop when checking whether a building is in the way.

Now pause at **32 s** and again at **32.3 s**. Exactly one new report
goes out between these pauses. Which stop heard it?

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
   * - 35 s
     - 132
     - 104
     - 29

The answer is **only stop 526**. Both arrows remain visible at 32.3 s
because they persist for 0.6 s after a delivery. The arrow to 186
represents the CAM sent at 31.984 s, which both sites heard. The arrow
to 526 represents the later CAM sent at 32.184 s. By **35 s**, buildings
along Juana de Vega hide the car from the square and the count at 186
remains 104.

What does the second receiver add?
----------------------------------

Finish the run. Stop 186 received 104 CAMs and stop 526 received 56.
That adds up to 160 receptions from just 159 transmissions. Use the
purple dots on the :ref:`map <acoruna-delivery>` to account for the
difference.

A reception is a sender–receiver pair. One broadcast can create two
receptions, so adding receiver totals double-counts reports heard at both
sites. Subtract the overlap to count distinct reports.

Both stops heard the same **19 CAMs** between 28.984 and 31.984 s.
Counting each report once gives **104 + 56 − 19 = 141** distinct
reports. All **37** reports unique to stop 526 came after the turn.
Of the 18 that neither site heard, three came at the start of the
trip and 15 at the western bend.

Stop 526 covers the road after the turn but leaves the western-bend
gap. Choose a placement criterion before deciding whether it helps.

* **Keep tracking the car after the turn.** Stop 526 supplies every
  remaining report on Juana de Vega.
* **Keep the interval between updates below one second.** The same
  site leaves the three-second gap at the western bend intact.
  To try another location, start with a clear view of that bend and
  check which reports you would lose on Juana de Vega.

Why do the dots bunch up in the turn?
-------------------------------------

Look at the spacing just before and during the turn onto Juana de
Vega. The car checks its motion every 100 ms. Either a change of
position greater than 4 m or a change of heading greater than 4°
can trigger a new CAM. Compare two pairs of consecutive reports.

* **Approaching the turn**, from 27.484 to 27.984 s, the car keeps
  a heading of 65.9° and moves 4.16 m. It takes five checks to pass
  the distance threshold.
* **In the turn**, from 30.384 to 30.484 s, the car moves only 0.71 m.
  Its heading changes from 81.2° to 85.8°. That 4.6° change triggers
  a report at the very next check.

The turn produces reports more densely in space than the straight
approach. So **141 out of 159** tells us the fraction of reports
received. For road coverage, divide the route into equal
lengths and check which sections have receptions. Mark a section where
the car sent nothing as unobserved, since it provides no test of reception. See the :doc:`CAM
generation study <../../doc/cam>` to explore how speed affects the
spacing between reports.

.. _acoruna-comparison:

Reproduce the comparison
------------------------

Run these commands from ``showcases/wireless/itsg5/acoruna``. Use the
OMNeT++ Python environment with NumPy and Matplotlib for the plot.
Start with **FreeSpace** as a control. The buildings remain on the
map, but the radio signal passes through them. Which misses would
you expect to persist if distance alone explained them?

.. code-block:: sh

   rodas --release -u Cmdenv -c FreeSpace -r 0 --result-dir=results/FreeSpace
   rodas --release -u Cmdenv -c Buildings -r 0 --result-dir=results/Buildings
   opp_scavetool query -l -T s \
       -f 'module =~ "**.cam" AND name =~ "cam*:count"' \
       results/FreeSpace/*.sca results/Buildings/*.sca

Follow one CAM through the recorded signals. The car submits it
(``camGenerated``), the radio starts sending it (``camTransmitted``)
and each successful receiver accepts a copy (``camReceived``). Here
all 159 submissions reached the air. In **FreeSpace**, both receivers
accepted all 159. The car was within radio range throughout the trip
under these settings.

To check the three-second gap, export just the receptions at 186
around the western bend. Then regenerate the delivery map.

.. code-block:: sh

   opp_scavetool export -F CSV-S -T v --start-time 10.2 --end-time 13.3 \
       -f 'module =~ "**.stop186.cam" AND name =~ "camReceived:*"' \
       -o - results/Buildings/*.vec
   python3 plot_delivery.py

The export contains just two rows of data. Subtract the reception
times in the first column to recover the gap of about three seconds
(13.284643 − 10.284635). The second column gives packet sizes in bytes.

To isolate number 24, remove its OpenStreetMap object from a copy
of the obstacle file and rerun **Buildings**.

.. code-block:: sh

   mkdir -p results
   sed '/id="761852918"/d' buildings.xml > results/without24.xml
   rodas --release -u Cmdenv -c Buildings -r 0 --result-dir=results/without24 \
       '--*.physicalEnvironment.config=xmldoc("results/without24.xml")'
   opp_scavetool query -l -f 'name =~ "camReceived:count"' results/without24/*.sca

.. list-table:: Distinct reports accepted out of 159 transmissions
   :header-rows: 1

   * - Obstacles
     - Stop 186
     - Stop 526
     - Both
     - At least one
   * - None
     - 159
     - 159
     - 159
     - 159
   * - All buildings
     - 104
     - 56
     - 19
     - 141
   * - All except No. 24
     - 119
     - 56
     - 19
     - 156

Repeat the export with ``results/without24/*.vec``. There are now 17
receptions in the same window. The 15 transmissions between the two
circles on the timeline all reached stop 186.

Counts alone do not identify which reports the stops heard in common.
For the two original runs, ``plot_delivery.py`` first checks that the
car’s positions and transmission times agree. It assigns the latest
SUMO position to each transmission and matches receptions within the
next millisecond. One sender and a separation of at least 100 ms make
that matching usable here. With overlapping senders, use packet
identifiers to distinguish their reports.

The reference runs use OMNeT++ 6.5.0, the :doc:`extended INET build
</COMPATIBILITY>` and SUMO 1.25.0. Stock INET 4.8.0 gave the same
totals for **FreeSpace** and **Buildings**.

Both runs last 48 s with OMNeT++ seed set 0 and SUMO seed 42. Every
100 ms, SUMO supplies a position. The car covers 411 m in 46.9 s with
a 10 m/s speed cap. Only the car sends CAMs. Independent GeoNetworking
beacons are disabled. The radios use ITS-G5 profile 1 at 5.9 GHz,
20 mW transmit power and −85 dBm receiver sensitivity.

Which inputs come from A Coruña?
--------------------------------

**Stops.** The `municipal bus stop layer
<https://ide.coruna.gal/server/rest/services/Publica/MOV_MOVILIDAD/FeatureServer/0>`__
(Cía. de Tranvías and Concello da Coruña) supplies the following
``STOP_LAT`` and ``STOP_LON`` values.

.. list-table::
   :header-rows: 1

   * - Stop
     - Latitude
     - Longitude
   * - 186
     - 43.367792°
     - −8.407103°
   * - 526
     - 43.367657°
     - −8.406388°

The map uses a local azimuthal equidistant projection centered on
stop 526. Stop 186 lies 57.95 m west and 15.00 m north of that origin.
SUMO uses metres east and north. The geographic coordinate system in
``ItsG5Coruna.ned`` converts the car's positions back to WGS 84 for its
reports.

**Streets and buildings.** The 330 m by 180 m map includes selected
surface streets and 112 building obstacles. SUMO builds junctions from
the mapped street shapes, directions and speed limits. Lane counts
are simplified and there is no timed signal plan. The scenario models
one route and excludes underground traffic.

Each obstacle uses a simplified convex outline of a mapped building,
which can fill recesses in the actual footprint. The assumed height is
3 m per mapped floor, or three floors when the count is missing. Both
antennas lie in a plane 1.5 m above ground. The model blocks an
intersected direct path completely and omits reflections, diffraction
and terrain. These choices make the obstruction experiment interpretable.
A field prediction needs surveyed antenna positions and packet
measurements along the route.

**Traffic.** The `city's mobility service
<https://ide.coruna.gal/server/rest/services/Publica/MOV_MOVILIDAD/FeatureServer>`__
also lists bus routes. The `urban observatory
<https://www.coruna.gal/en-cifras/gl/observatorio-municipal/observatorio-urbano-da-coruna?argIdioma=es>`__
describes average daily vehicle counts on main roads. To simulate a
specific rush hour, obtain counts by direction and time of day, turning
movements and signal timings at the square. A daily total cannot tell
us how many vehicles arrive during this trip.

Rebuilding the map
------------------

Map data © `OpenStreetMap contributors
<https://www.openstreetmap.org/copyright>`__. The derived databases
``coruna.net.xml`` and ``buildings.xml`` are available under the
`Open Database License 1.0 <https://opendatacommons.org/licenses/odbl/1-0/>`__.
SUMO edges retain the OSM way numbers with a minus sign for the reverse
direction. Obstacle IDs are building way numbers.

The `Geofabrik Galicia extract
<https://download.geofabrik.de/europe/spain/galicia.html>`__ used here
contains edits through 24 December 2026 at 21:21:14 UTC. Its SHA-256 is
``bb3657842b8c1b8ae167efdb3f9fe683ea8e3afb79c10a10b89f7c10bae716a0``.
The latest download changes over time. Use the bundled XML to reproduce
the results. To build from a local extract, run these commands with
Osmium Tool, SUMO's ``netconvert``, pyproj and Shapely 2 installed.
They replace the two map files.

.. code-block:: sh

   osmium extract -b -8.4100,43.3664,-8.4050,43.3686 galicia.osm.pbf -o square.osm
   python3 build_map.py square.osm

If a newer map splits a street, update the way numbers in
``build_map.py`` and ``coruna.rou.xml`` together before comparing trips.
