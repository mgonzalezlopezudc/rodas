19. Designing for failure
=========================

.. figure:: figures/landscapes/failures.webp
   :alt: One technician checks a diagnostic instrument connected to a car while
         another inspects the front wheel.
   :align: center
   :width: 100%

A missing command has several possible causes. Observe the source, each
transfer, acceptance and actuator separately before deciding which component
failed. Include age and integrity alongside presence.

.. list-table:: Observations for a command
   :header-rows: 1

   * - Symptom
     - Observation that discriminates it
   * - Missing
     - Source release, route acceptance, drop reason and destination count
   * - Stale
     - Generation timestamp and expiry compared with receiver time
   * - Corrupted
     - Integrity check result and captured payload, even when a frame arrived
   * - Late
     - Release, CPU completion, transmission and actuator timestamps against the deadline

A service offer is evidence of availability, not a successful call. The
`SOME/IP example <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/someip/README.md>`_
advertises an echo service. Use stock INET with a release build, source
``setenv`` and run its `configurations <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/someip/omnetpp.ini>`_
from ``examples/automotive/someip``.

.. code-block:: sh

   rodas --release -u Cmdenv -c Echo -r 0 --result-dir=/tmp/echo
   rodas --release -u Cmdenv -c NoReply -r 0 --result-dir=/tmp/no-reply

Predict the evidence when the provider suppresses replies. Both documented
runs have two finds and two offers. Echo has two replies and no timeout.
NoReply has no replies and two 50 ms timeouts. The offers show that
discovery succeeded. The timeouts show that the calls did not receive replies
within their waiting period. Inspect discovery and call counts separately.
The :doc:`SOME/IP lesson </users-guide/ch-someip>`
explains discovery. An incorrect service instance can instead prevent calls
from starting at all.

Design the rear car
-------------------

Draw a sensor, processor, gateway and actuator, with observation points at
release, gateway admission and output, and actuation. Pick a baseline and
two fault cases from the `platform configurations
<https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/omnetpp.ini>`_.
For example, DomainOutage drops the gateway arrival while DomainCutSingle
isolates the actuator branch. Predict each point before running. A mirrored
monitor can still receive a command when its actuator branch is cut. Dual
paths can share the source, processor or gateway. For example, a gateway
outage before the split can remove both outputs, so two links do not remove
all common causes. The `gateway outage example
<https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/gateway/README.md>`_
shows how accepted work and outage drops differ.

Allocate a delay budget from generation through actuation, including queueing,
output service and bus opportunities. The `timing study
<https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/timing-transport.md>`_
shows four late wheel samples during clock recovery with no missing samples.
A new combination of modules remains a design exercise until a runnable
configuration is checked. State the expected evidence for normal, missing,
stale, corrupted and late data. Move to :doc:`/research-guide/ch-experiment`
to turn these predictions into a controlled comparison.
