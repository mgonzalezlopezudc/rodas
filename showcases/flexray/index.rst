FlexRay timing and fault recovery
=================================

Imagine three electronic control units (ECUs) sharing a timetable. Each
uses its own oscillator. They first need to wake up, agree on the start of
a cycle and keep their clocks aligned. Then a sender can use its assigned
**slot**, a recurring opportunity to transmit.

The first three studies explain how this group of nodes (the **cluster**)
gets a common time base. The last three show what happens when another
sender uses an earlier slot, a link fails or a sample arrives too late.

.. toctree::
   :maxdepth: 1

   wakeup/doc/index
   startup/doc/index
   synchronization/doc/index
   scheduling/doc/index
   dependability/doc/index
   workloads/doc/index

Running the showcases
---------------------

Use the stock INET release build in :doc:`/README`. In the first four
studies, :download:`cluster.inc <cluster.inc>` selects a schedule from
``examples/flexray``. The last two use their own cluster files. All
use run 0, seed set 0 and 1 fs time resolution.

Cmdenv can report unused entries from ``cluster.inc``. For example,
the passive bus has no star on channel A, so the display settings
for ``starA`` have no effect. If a warning names a clock or a start
time, check which configuration overrides the common setting before
interpreting the timing plot.

Inside a ``FlexRayNode``, the host (``FlexRayDemoApp``) issues commands and
writes data. ``FlexRayController`` reads the shared schedule and acts on
local clock events. Each ``FlexRayPhy`` puts one channel's signal on the
wire. A **passive bus** connects the nodes directly. An **active star**
receives a signal on one branch and forwards it to the others. In Qtenv,
follow channel A in blue and B in green.

Reproducing the figures
-----------------------

The topology figures show the Qtenv network canvas at time zero with
OMNeT++ 6.5.0. Open ``ClusterStartup`` for the passive bus, ``StarWakeup``
for the A star, and ``SequentialWakeup`` for the mixed topology. Export the
module rectangle of ``FlexRayShowcase`` from the canvas before advancing
the simulation. The blue paths are channel A and the green paths are B.

To regenerate all seven plots after running the named configurations,
run the following from the RODAS root. The script reads the vector files with
OMNeT++'s Python result-analysis API and uses Matplotlib to render the figures.

.. code-block:: sh

   python3 showcases/flexray/analyze.py all

The figures are written to ``showcases/flexray/results/``. Replace ``all``
with ``wakeup``, ``startup``, ``synchronization``, ``synchronization-steps``, ``scheduling``,
``dependability`` or ``workloads`` to plot
one study. :download:`Analysis script <analyze.py>`.
