A split second on the road
==========================

A car inches past a sign. Two drivers trade places. A trailer goes
quiet with three bytes left to send. In each replay, pause the clock
and change one setting. What happens to the next event?

.. raw:: html

   <style>
   .drive-scene {display:grid;grid-template-columns:52% 1fr;gap:0 1.5rem;
     margin-block:1.75rem;align-items:center}
   .drive-scene img {display:block;border-radius:8px;width:100%}
   .drive-scene p {margin:0;line-height:1.55}
   .drive-scene p a.reference {display:block;font-size:1.2em;line-height:1.25;
     font-weight:bold;margin-bottom:.5rem}
   @media (max-width:48rem) {
     .drive-scene {display:block}
     .drive-scene p {margin-top:.8rem}
   }
   </style>

.. container:: drive-scene

   .. image:: ../roadworks/doc/media/roadworks-cover.webp
      :target: ../roadworks/doc/index.html
      :alt: A car beside the sea approaches the roadworks entry line.

   :doc:`Five metres to slow down <../roadworks/doc/index>`
   Send speed advice 10 ms before a traffic update, then 10 ms after it.
   Watch the speedometer as the blue car reaches the cones.

.. container:: drive-scene

   .. image:: ../merge/doc/media/merge-cover.webp
      :target: ../merge/doc/index.html
      :alt: A blue car and an amber car approach the same lane from two roads.

   :doc:`Who goes first? <../merge/doc/index>`
   A car on the main road offers to make room. See why a slightly
   longer target gap lets the ramp car cross eight seconds earlier.

.. container:: drive-scene

   .. image:: ../trailer/doc/media/trailer-cover.webp
      :target: ../trailer/doc/index.html
      :alt: At dusk a trailer's diagnostic display has seven blue bytes and three empty positions.

   :doc:`The missing three bytes <../trailer/doc/index>`
   Interrupt a diagnostic broadcast between two packets. Count down
   the time until two listeners give up and watch a fresh transfer begin.

.. toctree::
   :hidden:

   ../roadworks/doc/index
   ../merge/doc/index
   ../trailer/doc/index

How to read the replays
-----------------------

The browser plays recorded runs. The buttons below the picture jump to
events in the selected run. The buttons above it switch runs at the same
time. Use the arrow keys on the time slider to step through the recording.
Each film puts two runs on one clock, slowing down or pausing at the
decisive moment. Each page also includes the live Qtenv view and packet
captures for all three settings.

The scenes illustrate the simulation. The coast, buildings and truck
yard are scenery. The car positions come from the traffic simulator
SUMO. The network simulation supplies message times, requests and
application decisions. The trailer display assembles actual captured
bytes. One deterministic run per configuration illustrates the mechanism
under those inputs. It cannot tell us how often the outcome occurs.

Reproduce the nine runs
-----------------------

The recordings use OMNeT++ 6.5.0, the
:doc:`extended INET build </COMPATIBILITY>`, RODAS in release mode,
run 0 and seed set 0. Both road scenarios use embedded SUMO 1.25.0
with seed 42. The trailer needs no traffic simulator.

From the project root, activate the environment used for the
:doc:`release build </README>`. Run the following to replace the
three portable replays and their captures with fresh recordings.

.. code-block:: bash

   source setenv
   python3 showcases/automotive/replay/build.py

Add ``roadworks``, ``merge`` or ``trailer`` to select one comparison.
The first line gives the result directory under ``out/``. Each run
has a log, scalar and vector files, a CSV export and a packet capture.
To rebuild the players from these results without rerunning OMNeT++,
pass ``--reuse`` followed by that directory.

To regenerate the films and cover images, use a Python environment
with Playwright and its Chromium browser installed, and FFmpeg with
the H.264 encoder ``libx264`` on the path.

.. code-block:: bash

   python3 showcases/automotive/replay/film.py
