How to use this book
====================

You know how packets move through a network. Now put the receiving
computer inside a car. When a packet arrives, another network may still
have to carry a command, a processor must run a task and the road
simulation must advance before you can measure the effect. Which clock
should you read?

We will follow three cars. The front car sends a warning, the rear car
requests a lower speed and the middle car matters when we measure the
remaining gap. We introduce each piece of automotive equipment as we
need it. Basic OMNeT++ and INET experience will help you read the
configurations. You can learn Eclipse SUMO, the traffic simulator, here.

Choose a starting point
-----------------------

* **Work on paper.** Go to :doc:`/users-guide/ch-automotive-overview`.
  Cover the answer when you meet an exercise. Draw one line for each
  computer, mark the events and put units on the time axis. The worked
  examples and saved tables let you check your prediction.
* **Run a wired example.** Follow :doc:`/README` with stock INET 4.8.0
  and OMNeT++ 6.5.0. Install the SUMO development libraries even for
  this build. The little bus below needs no moving traffic or display.
* **Compare vehicle radios.** Read :doc:`/COMPATIBILITY` before choosing
  the extended build. Use it for the two radio profiles and congestion
  control. Keep the same INET checkout for compilation and execution.
  Qtenv is the graphical simulation environment. For 3D scenes you also
  need OpenSceneGraph support. The numerical exercises use Cmdenv, the
  command-line environment.

Read your first result
----------------------

Three electronic control units (ECUs) share a Controller Area Network
(CAN) bus. Each computer offers a frame at 1 ms. The same three offers
recur every 10 ms for ten rounds. If the order never changes, how many
times does the last sender lose the competition?

From the repository root with the release build ready, run one case in
a fresh directory. Keep the same shell open so the last command can
find the results.

.. code-block:: bash

   source setenv
   results=$(mktemp -d)
   (cd examples/can && rodas --release -u Cmdenv -c ClassicalCanArbitration -r 0 --result-dir="$results")
   opp_scavetool query -l -T s -f 'name =~ "canArbitrationLost:count" OR name =~ "packetReceived:count"' "$results"/*.sca

Read the module path before the number. The controller's loss counter
increases each time another sender wins. The diagnostic controller
loses twice per round, or 20 times. The body controller loses 10 times
and the powertrain controller never loses. Yet each application receives
20 frames from its two peers. A controller that loses arbitration waits
and tries again. Check your reasoning in :doc:`/users-guide/ch-can`.

Keep the three controllers in your notes for
:doc:`/users-guide/ch-reading-results`. Later, the
:doc:`arbitration lab </showcases/can/arbitration/doc/index>` uses four
senders, including a brake controller, and a separate monitor. The
senders have different periods, so the same group no longer competes
in every round.

Keep a notebook
---------------

For each run, record the configuration, build, seed, observation point
and time window. Distinguish results supplied with the book from numbers
you measured yourself. A diagram of the three cars connects the questions
across chapters. Each lab names its own network. In particular the
short-gap study changes how the middle car brakes.

The first two parts explain the networks. Part III opens with short
experiments you can explore in the browser. The labs that follow let
you check what you saw against packet captures and simulation results.
Part IV asks you to design the rear car. Part V tests decisions against
saved studies. Parts VI and VII follow the simulator's decisions and
evaluate their evidence. You can always return to one protocol through
:doc:`topics` or look up a term in the :doc:`glossary`.
