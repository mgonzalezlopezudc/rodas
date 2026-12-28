Five metres to slow down
========================

At 2.1 s the blue car is just **45 mm short** of seeing a roadworks sign.
Send the same advice 20 ms later and the car has already reached the sign.
Pause here and switch between **Send at 1.99 s** and **Send at 2.01 s**.
Which car has started to slow down?

.. raw:: html
   :file: roadworks.html

:download:`Keep the offline replay <roadworks.html>` or
:download:`download the comparison film <media/roadworks-comparison.mp4>`.
The blue arc briefly marks each message the car accepts. The transmitter
is farther along the road, outside the picture. The drawing interpolates
between samples, holding the car just before each marker until the
recorded crossing. Speed and requests follow the recorded events.

How far does a 20 ms head start go?
-----------------------------------

Both runs start at 10 m/s. A physical sign requests 4 m/s when the
front bumper reaches 30 m. Roadworks begin at 35 m. The car can
learn the same limit earlier by radio. In **Sign only** the sender
still transmits, but the car listens on another channel.

.. figure:: media/roadworks-comparison.mp4
   :class: controls no-scaled-link
   :width: 100%
   :alt: At 2.1 seconds only the upper car has slowed down. The film holds both clocks at 2.8 seconds to compare speeds.

   Watch the speed readings at **2.1 s**. Then follow each front bumper
   to the yellow line. The film slows down and holds both runs together
   at the same simulation time.

The first radio request becomes active at about 1.990192 s in the upper
run and 2.010192 s in the lower one. Both messages spend about 0.192 ms
in transit. The difference comes from which side of the **2.0 s traffic
update** they reach.

Every 100 ms, ``SumoScenarioManager`` takes a traffic snapshot and then
submits queued speed requests. The earlier request can go to SUMO at
2.0 s. The first lower speed, 9.55 m/s, appears at 2.1 s. The later
request waits until 2.1 s for submission. Its first lower speed appears
at 2.2 s.

.. list-table:: First sample at or beyond each marker
   :header-rows: 1
   :class: observation-table

   * - Run
     - Sign at 30 m
     - Entry at 35 m
   * - Before
     - 2.2 s at 9.10 m/s
     - 2.8 s at **6.40 m/s**
   * - After
     - 2.1 s at 10.00 m/s
     - 2.7 s at **7.30 m/s**
   * - SignOnly
     - 2.1 s at 10.00 m/s
     - 2.7 s at **7.75 m/s**

Why is the entry difference 0.90 m/s when the first speed drop was
only 0.45 m/s? The earlier car also reaches the entry **one sample
later**. It gets two extra reductions of 0.45 m/s by the time its
front bumper passes the marker. In the player, press **Entry** for
each run to compare the same place instead of the same instant.

Who still wants the limit?
--------------------------

Choose **After cancellation** in a connected run. The roadside
``RoadworkAdvice`` application cancelled its advice at 8 s.
``PhysicalRoadSign`` still has a separate request with ``SumoMobility``,
which uses the lowest active limit. The speed stays at 4 m/s. Replaying
the old update at 9 s leaves the radio request off.

The radio uses a private message on ITS-G5. Recognition is instantaneous
at the first qualifying sample. The painted coast is illustrative.
The comparison isolates request timing on this straight road and says
nothing about how far away a driver could read the sign.

Inspect the radio frames
------------------------

.. figure:: media/roadworks-qtenv.png
   :width: 100%
   :alt: A Qtenv arrow connects the radio station at 100 metres to the eastbound car just short of the blue line.

   **Before**, paused with Run Until at 2.15 s. The counter shows two
   radio frames received at the eastbound medium access control (MAC)
   layer. Only one roadworks request has become active.

Download the station's outgoing frames for
:download:`Before <media/Before-sign.pcapng>`,
:download:`After <media/After-sign.pcapng>` and
:download:`SignOnly <media/SignOnly-sign.pcapng>`. All three files
contain six frames. To find out what the car acted on, compare
``east.advice.activeLimit`` with ``east.physical.recognized`` and
``east.physical.entrySpeed`` in the vector file.

Run the 10 s experiment from the RODAS root after
:doc:`building extended INET and RODAS </README>`. Substitute
``After`` or ``SignOnly`` to change the run, or ``Qtenv`` for ``Cmdenv``
to see the canvas.

.. code-block:: bash

   source setenv
   cd showcases/automotive/roadworks
   rodas --release -u Cmdenv -c Before -r 0

:doc:`Replay another experiment or regenerate the comparisons <../../replay/index>`.
