Model and configuration lookup
==============================

Choose a measurement, then open the linked experiment for its input files,
commands and result checks. Start from the repository root with the
:doc:`selected framework </COMPATIBILITY>` and a release build. Source
``setenv`` and change to the directory containing the configuration.
Use ``-c`` for its name, ``-r 0`` for the first run and ``-f`` when the input
file differs from ``omnetpp.ini``. Use a fresh results directory per case.

Inside the vehicle
------------------

The following examples run with stock INET. They need the SUMO build
dependencies but no traffic simulation or graphical display.

.. list-table::
   :header-rows: 1

   * - Example and inputs
     - Configuration
     - Observation
   * - `CAN <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/can/README.md>`_
     - ``ClassicalCanArbitration``
     - Losses per controller and receptions per application in the scalar file
   * - `FlexRay <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/flexray/README.md>`_
     - ``PassiveBus``
     - Group ``cycleStarted`` timestamps by cycle and compare spread in µs
   * - `Signals <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/signals/README.md>`_ with ``vehicle.dbc``
     - ``Vehicle``
     - Decode speed in km/h from captured bytes
   * - `LIN <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/lin/README.md>`_ with ``body.ldf``
     - ``Nominal`` and ``Missing``
     - Count headers, valid frames and unanswered polls
   * - `Gateway <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/gateway/routing.md>`_ with ``routing.ini``
     - ``Routes`` and ``GatewayQueue``
     - Match input identifiers, residence time in ms and output bytes
   * - `Processor <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/ecu/README.md>`_
     - ``Preemptive`` and ``Nonpreemptive``
     - Compare completion with transmission time in ms
   * - `Services <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/someip/README.md>`_
     - ``Echo`` and ``NoReply``
     - Count discovery offers, replies and timeouts separately

The `automotive example index <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/README.md>`_
also covers `schedule import <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/fibex/README.md>`_,
`changing signals <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/signals/dynamic.md>`_ and
`J1939 and diagnostic addressing <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/signals/protocol-profiles.md>`_.
For a value that survives multiple protocols, start at
:doc:`/design-guide/ch-signals` and follow the gateway's routing rule.

On the road
-----------

Use the extended INET build for the radio comparisons in this edition.
These cases also run SUMO. Follow :doc:`/research-guide/ch-reproduction`
for the exact versions, recording settings and limits of the reruns.

* `Connected cars <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/connected/README.md>`_ uses
  ``cars.sumocfg``. For two warnings use ``multievent.ini``,
  ``MultiEvent`` and ``MultiCancelLatest``. Follow the :doc:`third command
  </design-guide/ch-cooperation>` through each 2.4 s run. Compare
  ``expiresMs`` in milliseconds with ``BrakeRelease`` time in seconds.
* `Platform <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/README.md>`_ compares
  ``DistributedLate`` and ``DomainLate`` through 1.2 s. The
  :doc:`phase table </research-guide/ch-phase>` stores elapsed milliseconds
  in ``actuator_ms`` and ``reaction_ms``. Add ``event_ms`` to get absolute
  time. Use ``step_ms`` and ``event_ms`` together to match layouts.
* `Intersection priority <https://github.com/mgonzalezlopezudc/rodas/blob/main/showcases/wireless/itsg5/sumo/intersection.ini>`_
  uses ``DemandFixed`` and ``DemandRequests``. Match the station to its
  approach before comparing journey times in seconds. See
  :doc:`/design-guide/ch-infrastructure`.

Find the source of a number
---------------------------

Read the selected configuration and its inherited settings first. Then
look up the module declaration for its defaults, units, gates and signals.
For example, compare the `CAN controller <../ned/rodas.linklayer.can.mac.CanMac.html>`__
with the `shared bus <../ned/rodas.physicallayer.wired.can.CanBus.html>`__.
The `C++ controller implementation <../cpp/CanMac_8cc.html>`__ leads to
the handler that emits a signal. Follow :doc:`/developers-guide/ch-modeling`
for a worked trace.

Use ``.sca`` for summary counts, ``.vec`` with its ``.vci`` index for
time series and packet captures for serialized bytes. OMNeT++ timestamps
are in seconds. Convert them before comparing a millisecond table.
:doc:`/users-guide/ch-reading-results` explains how to join observations
without assuming that a count identifies a particular packet.
