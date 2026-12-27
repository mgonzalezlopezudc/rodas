FlexRay timing and fault recovery
=================================

A following car receives a braking warning and its controller needs a recent
command. Inside a vehicle, electronic control units (ECUs) exchange such
values with other controllers. FlexRay provides a repeating communication
cycle with assigned opportunities to send them. A **cluster** is the group
of ECUs sharing that schedule.

Before a scheduled value can travel, the hardware must wake, the controllers
must establish a cycle, and their local clocks must stay aligned. A
**slot** is an opportunity in that cycle. Its timing, the state of each
channel and the age of the value all affect what a receiver can use.

In these labs three ECUs exchange numbered samples. Keep track of
the sample number at both ends. If a number disappears, look for the
last place you saw it. Was the receiver awake? Had it joined the cycle?
Did the sender replace the value before its slot arrived?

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

Start with :doc:`wakeup/doc/index`. A controller can wake its peers
well before it finishes sending the wakeup pattern.
