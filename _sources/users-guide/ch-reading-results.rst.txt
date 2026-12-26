Reading a simulation result
===========================

.. figure:: figures/landscapes/reading-results.webp
   :alt: At a roadside lookout, an engineer compares the timing of three signals
         on a laptop.
   :align: center
   :width: 100%

In the :doc:`first CAN example </README>` the diagnostic controller
loses arbitration 20 times. Its first frame takes 718 µs from release to
confirmation, yet the controller reports a delay of just 266 µs. Where
did the other 452 µs go?

Repeat one run
--------------

Activate RODAS and run the example from the repository root. Use a fresh
directory to keep samples from earlier runs out of the results.

.. code-block:: sh

   cd examples/can
   out=$(mktemp -d)
   rodas --release -u Cmdenv -c ClassicalCanArbitration -r 0 \
       --result-dir="$out"

In ``omnetpp.ini``, ``[General]`` gives the common settings. The
``-c`` option selects a named configuration and ``-r 0`` selects its
first run. Here the network has three electronic control units (ECUs).
Each generates a frame at 1 ms and every 10 ms after that.

Read the module name first
--------------------------

A **scalar** records one value for the run, such as a count or a mean.
The ``.sca`` file can contain many results with the same name.

.. code-block:: sh

   opp_scavetool query -l -T s \
       -f 'name =~ "canArbitrationLost:count" OR name =~ "packetReceived:count"' \
       "$out"/*.sca

Find ``packetReceived:count``. The **bus** counts 30 frames, ten from
each sender. Each **application** counts 20 receptions because it hears
both peers. Adding the three application counts would count each frame
twice. To find the 20 lost bids, look at ``diagEcu.can[0].mac``, the
media access controller on the diagnostic ECU's first CAN interface.

Follow a single message
-----------------------

A **vector** records a sequence of values and their sample times.
Export the queue and controller vectors from the ``.vec`` file.

.. code-block:: sh

   opp_scavetool export -F CSV-R \
       -f 'name =~ "queueingTime:vector" OR name =~ "canTxDelay:vector"' \
       -o "$out/delay.csv" "$out"/*.vec

In the rows with ``type`` equal to ``vector``, pair the first number
in ``vectime`` with the first in ``vecvalue``, the second with the
second, and so on. Times and both delay values here are in seconds.
For the diagnostic controller the first ``canTxDelay`` sample is
``0.000266`` at ``0.001718``. That means the controller reported
a 266 µs interval at 1.718 ms.

.. figure:: figures/can-first-round.svg
   :alt: All three frames are ready at 1 ms. The diagnostic queue holds its frame until 1.452 ms. Its controller confirms success at 1.718 ms.
   :width: 100%

   The diagnostic frame waits through two other transmissions.
   The 6 µs gaps are the three bit times between frames at 500 kbit/s.

The missing 452 µs turn up in ``diagEcu.can[0].queue``. It records its
first ``queueingTime`` sample at 1.452 ms, when the controller wins
arbitration. Under the default policy, the frame stays in the queue
through both losses. Only then does the controller take it out.

Add the wait to the controller delay to get **452 + 266 = 718 µs**.
Check the sum against the timestamps. The frame was ready at 1 ms and
the controller confirmed success at 1.718 ms.

This sum works because the two intervals meet exactly in this run.
A different queue policy or a retry after an error can change which
intervals the controller records. To measure delivery at a receiver,
match the original release to a reception at that receiver.

Compare two configurations
--------------------------

* Check the network, run number, seed set and simulation time limit.
  A run number can select a different combination of parameters in
  each configuration. Use the same offered traffic when comparing
  two scheduling policies.
* Count how many messages arrived before comparing delay. A policy
  that drops late messages can reduce the mean delay among survivors.
  Also check whether the last message had time to finish.
* Use the measurement point that answers the question. In the
  :doc:`traffic example </showcases/mobility/sumo/doc/index>`, receipt
  of a warning, submission of a speed request and the first change in
  measured speed are three separate events.

For more experiments, try :doc:`four competing senders
</showcases/can/arbitration/doc/index>` or the
`automotive examples <https://github.com/mgonzalezlopezudc/rodas/tree/main/examples/automotive>`_.
