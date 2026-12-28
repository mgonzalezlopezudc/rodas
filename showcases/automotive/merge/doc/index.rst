Who goes first?
===============

The blue car has priority. The amber car wants to join its lane.
Ask the blue car to leave a 7.2 s gap and the amber car stops.
Ask for **one tenth of a second more** and the amber car crosses
**eight seconds earlier**.

.. raw:: html
   :file: merge.html

Press **Ramp stops** in the 7.2 s run, then switch to **7.3 s target**.
At the very same instant, the amber car is travelling at 9.81 m/s.
:download:`Save the offline replay <merge.html>` to try it without RODAS.

The report that changes the order
---------------------------------

Both cars broadcast Cooperative Awareness Messages (CAMs) carrying
position and speed. The arc marks a fresh report from the ramp car
that the mainline application accepted. The counter stops when the
blue car reaches the shared lane. Each speed reading changes to that
car's crossing time when it gets there.

.. figure:: media/merge-comparison.mp4
   :class: controls no-scaled-link
   :width: 100%
   :alt: The upper amber car stops and waits for the blue car. The lower amber car keeps moving and crosses first.

   Watch the mainline cap just after **10.1 s**. The film holds
   both runs at the same simulation times to show the change.
   :download:`Download the film <media/merge-comparison.mp4>`.

In the upper run the ramp car stops at 10.1 s. At **10.186 s** the
mainline controller receives a report saying the ramp car is stationary.
There is no longer an arrival time it can estimate from that speed.
It withdraws the speed cap. The blue car can accelerate. When the ramp
car starts moving again, the mainline controller briefly requests another
cap, but the blue car is already close to the crossing and goes first.

In the lower run the ramp car stays in motion. It reaches the shared
lane at 11.3 s. A report from beyond the merge point leads the blue car
to release its cap at about 11.386 s.

.. list-table:: First traffic sample in the shared lane
   :header-rows: 1
   :class: observation-table

   * - Run
     - Mainline
     - Ramp
     - Lowest ramp speed on approach
   * - Control, no advice
     - **9.6 s**
     - 11.3 s
     - 6.17 m/s
   * - NearLow, 7.2 s
     - **16.3 s**
     - 19.3 s
     - 0 m/s
   * - NearHigh, 7.3 s
     - 15.8 s
     - **11.3 s**
     - 6.17 m/s

The control reveals a surprise. The ramp car crosses at **11.3 s**
both with the longer target and without advice. What changes is the
blue car's arrival. It takes 6.2 s longer to get there.

Why 7.3 seconds becomes 4.5
----------------------------

The mainline ``CooperativeMergeApp`` estimates how long the ramp car
needs to reach the junction using its reported position, speed and
the age of that position. It adds the target gap and divides its own
remaining distance by the resulting time. It can ask ``SumoMobility``
to slow down, at most maintaining its current speed.

The cars make no reservation. SUMO still controls acceleration and
right of way. In the 7.3 s run, the achieved separation is
**15.8 − 11.3 = 4.5 s**. These two nearby settings illustrate the
interaction on this particular approach with a known peer. The result
does not establish a general threshold for merging.

The drawing enlarges both cars and stretches the lateral distances.
It interpolates front-bumper positions between SUMO updates and holds
the last approach position until the crossing sample. The crossing time
is the first 100 ms sample at or beyond 161.8 m along the X axis.
Event buttons jump to the first whole millisecond at or after the event.
The speed minimum covers only the approach.

Follow a report in Qtenv
------------------------

.. figure:: media/merge-qtenv.png
   :width: 100%
   :alt: At the merge, Qtenv shows an arrow from the ramp to the mainline and 17 reports received.

   **NearLow**, with Run Until set to 6.1 s. The panel counts CAMs
   decoded by the mainline service. The replay counts reports that also
   pass the controller's checks on sender and age.

Open the ramp transmitter captures for
:download:`Control <media/Control-ramp.pcapng>`,
:download:`NearLow <media/NearLow-ramp.pcapng>` or
:download:`NearHigh <media/NearHigh-ramp.pcapng>`. Look for the report
near 10.186 s in **NearLow**. To see the decision, compare
``main.advice.mergeCamAge`` with ``main.advice.mergeTarget`` in the
vector file. A value of −1 withdraws the request.

Run the 21 s comparison from the RODAS root after
:doc:`building extended INET and RODAS </README>`. Substitute
``NearHigh`` or ``Control`` to change the run. Use ``Qtenv`` in place
of ``Cmdenv`` for the live view.

.. code-block:: bash

   source setenv
   cd showcases/automotive/merge
   rodas --release -u Cmdenv -c NearLow -r 0

:doc:`Replay another experiment or regenerate the comparisons <../../replay/index>`.
