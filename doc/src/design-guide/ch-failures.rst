19. Designing for failure
=========================

.. figure:: figures/landscapes/failures.webp
   :alt: One technician checks a diagnostic instrument connected to a car while
         another inspects the front wheel.
   :align: center
   :width: 100%

A monitor records a brake command. The actuator never applies it.
Before blaming the actuator, draw the two branches of the
:doc:`domain layout <ch-architecture>`. The monitor sees Ethernet.
The actuator listens on FlexRay. Which part of the path have you
actually checked?

Trace one command by its serial number. First establish where it
arrived. Then check whether the receiver could use it.

.. list-table:: Observations for a command
   :header-rows: 1

   * - Symptom
     - What to check
   * - Missing
     - Find the last point that recorded the command. Did the next
       component report a drop?
   * - Stale
     - Compare the generation time and validity with the receiver's
       clock. Was the command still valid when it arrived?
   * - Corrupted
     - Compare the captured bytes and the integrity check result.
       Which bytes did the check cover?
   * - Late
     - Compare the actuator time with the deadline. Use processor
       and transmission times to locate the delay.

A command can be late and still valid. For example, a command that
arrives after 5 ms misses a 2 ms deadline even if it stays valid for
a full second.

What does a service offer prove?
--------------------------------

The `SOME/IP example <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/someip/README.md>`_
advertises an echo service. Use stock INET with a release build, source
``setenv`` and run its `configurations <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/someip/omnetpp.ini>`_
from ``examples/automotive/someip``.

.. code-block:: sh

   rodas --release -u Cmdenv -c Echo -r 0 --result-dir=/tmp/echo
   rodas --release -u Cmdenv -c NoReply -r 0 --result-dir=/tmp/no-reply

If the provider suppresses replies, which counters should change?
Both runs have two discovery requests and two offers. In ``Echo`` the
client receives two replies. In ``NoReply`` it receives none. Each call
times out after 50 ms. Discovery succeeded in both runs. To check a
call, match its request to a reply or timeout.

The :doc:`SOME/IP lesson </users-guide/ch-someip>`
explains discovery. An incorrect service instance can instead prevent calls
from starting at all.

Design the rear car
-------------------

Return to the 810 ms braking warning. Use the extended INET build
with SUMO for the `platform configurations
<https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/omnetpp.ini>`_.
In ``DomainOutage`` the gateway rejects arrivals during an outage.
In ``DomainCutSingle`` a break isolates the actuator's FlexRay branch.
For each fault, predict which receivers should see command 1.

Start at the repository root with the extended build active. The
first 1.2 s cover both the warning and the next traffic updates.

.. code-block:: sh

   cd examples/automotive/platform
   out=$(mktemp -d)
   for run in Domain DomainOutage DomainCutSingle; do
       mkdir "$out/$run"
       rodas --release -u Cmdenv -c "$run" -r 0 --sim-time-limit=1.2s \
           --result-dir="$out/$run" > "$out/$run/log" 2>&1 || break
       grep -E 'BrakeCommand |Gateway event=|Ethernet monitor|BrakeActuation ' "$out/$run/log"
   done

.. list-table:: Command 1 in the rear car, rounded to the nearest microsecond
   :header-rows: 1
   :class: observation-table

   * - Configuration
     - Gateway decision
     - Ethernet monitor
     - FlexRay actuator
   * - ``Domain``
     - Forward at 811.484 ms
     - 811.491 ms
     - 812.146 ms
   * - ``DomainOutage``
     - Drop at 811.484 ms
     - No copy
     - No copy
   * - ``DomainCutSingle``
     - Forward at 811.484 ms
     - 811.491 ms
     - No copy

Only the cut reproduces our opening observation. The monitor sees
the same bytes at the same time as in the baseline. To distinguish
the two runs, follow the other branch. In the outage the command
never reaches the fork. Even a second FlexRay channel downstream
would depend on the same gateway. The `gateway outage example
<https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/gateway/README.md>`_
also distinguishes work already in progress from new arrivals.

**Exercise.** Could a delivery rate of 100% rule out a
timing failure? The `timing study
<https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/timing-transport.md>`_
delivered all 113 wheel samples, yet four missed the deadline.
Count deliveries first, then compare each delay with its deadline.
In :doc:`/research-guide/ch-experiment` we turn that distinction into
a prediction about when the rear car slows down.
