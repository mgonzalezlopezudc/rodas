.. _reading-a-simulation-result:

4. Measuring a frame’s delay
============================

.. figure:: figures/landscapes/reading-results.webp
   :alt: At a roadside lookout, an engineer compares the timing of three signals
         on a laptop.
   :align: center
   :width: 100%

You are investigating a late frame in the rear car. The controller
reports 266 µs for transmission, yet 718 µs pass between the instant
the application makes the frame ready and the instant the sender
confirms success. Could both numbers describe the same frame?

We can answer this with the :doc:`three-controller example </README>`.
It replaces the braking application with three periodic sources so
that we know exactly when each frame becomes ready. We will use the
diagnostic controller, the one that waits longest, as a probe.

Repeat one run
--------------

Activate RODAS and run the example from the repository root. Use a fresh
directory to keep samples from earlier runs out of the results.

.. code-block:: sh

   cd examples/can
   out=$(mktemp -d)
   rodas --release -u Cmdenv -c ClassicalCanArbitration -r 0 \
       --result-dir="$out"

In ``omnetpp.ini``, ``[General]`` sets a 100 ms run length. Read
the identifiers under ``[Config ClassicalCanArbitration]``, the
configuration selected by ``-c``. We use its first run (``-r 0``).
The powertrain and body controllers use base identifiers ``0x100`` and
``0x200``. The diagnostic controller uses the extended identifier
``0x10000001``. Its top 11 bits give ``0x400``. These prefixes already
differ, so we can predict the order without examining the extension.

At 1 ms all three frames become ready. Powertrain wins, then body,
then diagnostics. The sources repeat every 10 ms, giving ten rounds
in 100 ms. How many times does the last sender lose?

Read the module name first
--------------------------

A **scalar** records one value for the run, such as a count or a mean.
The ``.sca`` file can contain many results with the same name.

.. code-block:: sh

   opp_scavetool query -l -T s \
       -f 'name =~ "canArbitrationLost:count" OR name =~ "packetReceived:count"' \
       "$out"/*.sca

At ``diagEcu.can[0].mac`` look for **20 lost bids**. The controller
loses to powertrain, then to body, in every round. All ten diagnostic
frames still go through. A lost bid measures contention.

Now find ``packetReceived:count``. At the bus you should see 30 frames,
ten from each sender. Each application receives 20, ten from each of
its two peers. Sum the three application counts and you get 60
deliveries. We can reconcile the two totals because each successful
transmission reaches two applications in this network.

Follow a single message
-----------------------

A **vector** records a sequence of values and their sample times.
The sample time says when the statistic was recorded. The value can
describe an interval that began earlier. Export the queue and controller
vectors from the ``.vec`` file.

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

Read the figure backwards from confirmation. Subtracting 266 µs
from 1.718 ms puts the start of the reported interval at 1.452 ms.
Which event occurred there?

The missing 452 µs turn up in ``diagEcu.can[0].queue``. It records its
first ``queueingTime`` sample at 1.452 ms, when the controller wins
arbitration. Under the default policy, the frame stays in the queue
through both losses. Only then does the controller take it out.

Check the wait against the other two rows. The first two frames
each take 220 µs. The next sender waits another three bit times before
starting. At 500 kbit/s that gap lasts 3 × 2 = 6 µs. The diagnostic
frame therefore waits **2 × (220 + 6) = 452 µs**. Add its own 266 µs
to get 718 µs, exactly the interval from 1 ms to 1.718 ms.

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

.. admonition:: Exercise · Find the missing timestamp

   A colleague wants to use 718 µs as the delivery delay at the
   dashboard. Which extra observation would you ask for?

   **Check the receiving ECU.** Match a reception at its application
   to this release. The sender's confirmation closes the interval we
   measured. It cannot tell us whether the dashboard's filter admitted
   the frame.

For more experiments, try :doc:`four competing senders
</showcases/can/arbitration/doc/index>` or the
`automotive examples <https://github.com/mgonzalezlopezudc/rodas/tree/main/examples/automotive>`_.

If the frame has yet to reach the controller, look one stage earlier.
:doc:`The processor timeline </design-guide/ch-scheduling>` separates
the wait for a processor from the wait for the output link.

Could we remove the competition by giving the diagnostic sender a
regular turn? :doc:`ch-flexray` shows why a reserved turn can still
leave a new sample waiting for almost an entire cycle.
