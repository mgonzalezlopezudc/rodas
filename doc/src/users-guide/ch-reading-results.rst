Reading a simulation result
===========================

.. figure:: figures/openings/reading-results.svg
   :alt: The diagnostic controller loses 20 bids across the run. Its first frame takes 718 microseconds from release to confirmation.
   :align: center
   :width: 100%

In the :doc:`first CAN example </README>` the diagnostic controller loses
arbitration 20 times. How much does that delay a message? A count alone
cannot tell us. We need to find when the message became ready, when it
won access and when the sender learned it had succeeded.

Repeat one run
--------------

After activating RODAS, start at the repository root. The following
commands keep the output in a fresh directory so a previous run cannot
contribute samples to the comparison.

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

Look at ``diagEcu.can[0].queue``. Its first ``queueingTime`` sample
is 452 µs at 1.452 ms. With the default queue policy the controller
leaves the frame in the queue when it loses. It takes the frame out
when it wins. In this round the total from release to confirmation is
**452 + 266 = 718 µs**. You can also subtract 1 ms from 1.718 ms.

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
