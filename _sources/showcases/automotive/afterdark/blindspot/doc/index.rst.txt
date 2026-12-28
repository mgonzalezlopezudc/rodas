Behind the van
==============

The car's sensor cannot see around the delivery van. A roadside sensor can.
It takes one last look at **4.000 s**. By the time the car receives
the report, the sensor has already gone quiet.

Leave the cursor at **5.1 s** and switch the cutoff between **4.001 s**
and **4.000 s**. One millisecond decides whether the car is stationary
at that instant. Then drag back to **4.1 s** and step forward with
the right arrow. When do the speed traces first separate?

.. image:: blindspot.webp
   :class: no-scaled-link night-art
   :alt: A yellow car follows a van towards a crossing. A roadside sensor overlooks the pedestrian beyond the van.

.. raw:: html

   <template id="night-data">

.. csv-table::
   :file: blindspot.csv
   :header-rows: 1

.. raw:: html

   </template>

.. include:: ../../controls.inc

.. raw:: html
   :file: replay.html

Follow observation 40
---------------------

SUMO supplies positions and speeds every 100 ms. The roadside
``PedestrianExperiment`` checks whether it can see the pedestrian
at each step. The van blocks a sight line if it intersects a circle
of radius 3 m around the van's centre. The car's own sensor first
sees the pedestrian at **11.5 s** in these runs.

* **At 3.900 s** the roadside sensor takes observation 39. The car
  receives it at 3.901192 s. The predictor leaves the speed request alone.
* **At 4.000 s** the sensor checks the cutoff before taking observation
  40. A cutoff of 4.000 s suppresses it. A cutoff of 4.001 s leaves
  that sample in the transmitter's queue.
* **At 4.001 s** the 1 ms processing delay ends. The queued observation
  goes out over ITS-G5, the vehicle radio link. Suppressing future
  samples leaves this transmission intact.
* **At 4.001192 s** the car receives the report. The predictor projects
  the pedestrian's motion to the crossing and compares the two estimated
  arrival times. It asks ``SumoMobility`` for a speed limit of zero for
  two seconds.

The event that matters is a **new observation**. The car can keep a
report for 500 ms, but its predictor runs when it gets a report or
makes a local observation. Keeping observation 39 in memory cannot
trigger another decision on its own.

.. figure:: stop-timer.png
   :figclass: night-trace stop-timer
   :alt: Qtenv shows the scheduled brake release and its arrival time of 6.001192075438557 seconds.

   Pause just after 4.001192 s in Qtenv and inspect
   ``releaseExperimentalBrake`` under scheduled events. Its arrival time
   is already set for 6.001192 s. Select the inspector to see the
   simulation clock as well.

From a request to a stop
------------------------

What did the fortieth report add? **The pedestrian turned.** Extend the
direction of travel in report 39 and the line misses the crossing point
by 2.31 m. The next report places the pedestrian on a northbound path
that passes just 0.24 m from the point. That brings it inside the
predictor's 2 m limit. The predictor also requires both parties to be
moving, with arrivals in the next 10 s and no more than 5 s apart.
These thresholds are choices for this example.

.. figure:: walker-turn.svg
   :alt: The projected path at 3.9 s misses the 2 m circle. At 4.0 s the pedestrian turns north and the new projection passes within 0.24 m of the centre.

   The white cross marks the crossing point. Each grid square spans
   one metre. The arrows extend the pedestrian's current heading.
   Their lengths carry no speed information.

The two observations below come from replaying the SUMO trajectory
and applying the private message format's rounding to centimetres
and centimetres per second. The crossing point is at (54.80, 58.40) m.

.. list-table:: Reconstructed observations in scene coordinates
   :header-rows: 1

   * - Report
     - Position (m)
     - Velocity (m/s)
   * - 39
     - (54.84, 56.00)
     - (1.33, 0.41)
   * - 40
     - (55.04, 56.34)
     - (0.00, 1.32)

For report 40 the eastward speed is zero. Its projected line stays
at 55.04 m east, just 0.24 m from 54.80 m. Now look for the effect
in the recorded speeds.

.. list-table:: Speed samples on either side of the decision
   :header-rows: 1

   * - Simulation time
     - Cutoff at 4.000 s
     - Cutoff at 4.001 s
   * - 4.1 s
     - 4.380 m/s
     - 4.380 m/s
   * - 4.2 s
     - 4.149 m/s
     - 3.930 m/s
   * - 5.1 s
     - 2.368 m/s
     - 0 m/s
   * - 7.0 s
     - 0.462 m/s
     - 2.340 m/s

The first different speed appears at **4.2 s**. Look again after the
request expires at **6.001192 s**. The car that stopped is travelling
faster at 7 s. The van and the traffic signal also influence the two
trajectories. A stop request in this experiment cannot establish whether
a collision would otherwise have occurred.

Choose **Ignore radio** to leave the transmitter running but prevent the
car from using reports. Its 120 speed samples match the 4.000 s cutoff.
Choose **No cutoff** and the curve matches 4.001 s. The last of 120
roadside samples falls exactly at the end of the run. Only 119 reports
can arrive by then.

Run the crossing
----------------

Use the :doc:`extended release build <../../index>` and run from the
RODAS root. The ten configurations share a 12 s window.

.. code-block:: bash

   python3 showcases/automotive/afterdark/record.py blindspot
   (cd showcases/automotive/afterdark/blindspot && rodas --release -u Qtenv -c Cut4001 -r 0)

Open :download:`the observation times and speed traces <blindspot.csv>`.
Each row ends with the speed samples, in m/s, starting at 0.1 s. The
`pedestrian example <https://github.com/mgonzalezlopezudc/rodas/tree/main/examples/automotive/perception>`__
supplies the junction and the sensor models. The sensor sends a private
observation format on port 60004. For a standard Collective Perception
Message, see :doc:`the Salzburg crossing
</showcases/wireless/itsg5/salzburg/doc/index>`.

To check the turn independently, export the first 4.1 s of the same
traffic input. SUMO labels each step by its start time. RODAS reads
the state at the end of the step, so inspect the ``walker`` entries
at 3.800 and 3.900 s for observations 39 and 40. The heading changes
from about 73 degrees clockwise from north to zero.

.. code-block:: bash

   sumo -c examples/automotive/perception/crossing.sumocfg --seed 42 \
       --end 4.1 --precision 9 --fcd-output out/crossing.fcd.xml

Next, :doc:`follow the sixth warning <../../airtime/doc/index>`.
Why can two transmitters lose track of each other even when all their
messages get through to a third car?
