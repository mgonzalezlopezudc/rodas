18. Cooperative driving
=======================

.. figure:: figures/landscapes/cooperation.webp
   :alt: Two cars brake near a fallen branch and send warnings to a third car
         behind them.
   :align: center
   :width: 100%

The front car cancels its warning. The rear car keeps braking. Did the
cancellation get lost? Before you look for a dropped packet, check what
the middle car has sent.

In the `overlapping hazard example
<https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/connected/multi-event.md>`_,
two cars each send their first road warning (DENM). Both use sequence
number zero. The rear car distinguishes the two :term:`actions <Action>`
by their senders. Station 10 is the front car and station 11 is the
middle car. Each warning lasts 1,000 ms from detection unless its
sender cancels it first.

.. raw:: html

   <figure class="route-map" aria-label="How two warnings control the same brakes">
     <p>How two warnings control the same brakes<small>Follow the active warnings in the rear car during the MultiEvent run.</small></p>
     <ol aria-label="Changes in the rear car’s list of warnings">
       <li class="device vehicle"><strong>810 ms</strong>Front car warns. Action 10/0 expires at 1,810&nbsp;ms.</li>
       <li class="device vehicle"><strong>1,210 ms</strong>Middle car warns. Action 11/0 expires at 2,210&nbsp;ms.</li>
       <li class="device brake"><strong>1,310 ms</strong>Front car cancels 10/0. Action 11/0 still calls for braking.</li>
     </ol>
     <p>Times mark events at the senders. The rear car receives each radio message a fraction of a millisecond later.</p>
   </figure>

Each time the list changes, the rear car sends a **snapshot** over CAN.
It gives the actuator a new command number, the braking demand and how
long the demand remains valid. Both warnings request the same
deceleration, 4.5 m/s². The car keeps that value and uses the latest
expiry among the active warnings. It never adds the two decelerations.

Run and predict
---------------

In ``MultiEvent`` the front car cancels first. In ``MultiCancelLatest``
the middle car cancels instead, at 1,410 ms. Which run should end
braking sooner? Cross out the cancelled action in each run and write
down the expiry of the one that remains.

Use the :doc:`extended release build </COMPATIBILITY>` with SUMO.
Source ``setenv`` at the repository root, then run both `configurations
<https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/connected/multievent.ini>`_
for the full 2.4 s.

.. code-block:: sh

   cd examples/automotive/connected
   out=$(mktemp -d)
   for run in MultiEvent MultiCancelLatest; do
       mkdir "$out/$run"
       rodas --release -u Cmdenv -f multievent.ini -c "$run" -r 0 \
           --cmdenv-express-mode=false --result-dir="$out/$run" \
           > "$out/$run/log" 2>&1 || break
       grep -E 'BrakeCommand |BrakeActuation .*disposition=(apply|update)|BrakeRelease ' "$out/$run/log"
   done

Find ``serial=3`` in each log. The sender reports ``cancel=1`` because
one action ended. It also reports ``active=1`` because another remains.
The actuator accepts the new snapshot in FlexRay slot 3. Repeating
the same serial number in later slots does not restart its timer.

.. list-table:: What happened after the third command in run 0
   :header-rows: 1
   :class: observation-table

   * - Configuration
     - Action still active
     - Actuator update
     - Brake release
     - Lowest rear speed
   * - ``MultiEvent``
     - ``11/0``
     - 1,312.146 ms
     - 2,210 ms
     - 8.745 m/s at 2,300 ms
   * - ``MultiCancelLatest``
     - ``10/0``
     - 1,412.146 ms
     - 1,810 ms
     - 10.545 m/s at 1,900 ms

Check ``BrakeRelease`` against the ``vehicleSpeed:vector`` samples at
``rear.response``. In both runs the lowest speed appears **90 ms after
release**. At 2,210 ms the actuator withdraws its request, but the
traffic manager reads the 2,300 ms speed before submitting that
withdrawal. The same :doc:`order of operations </users-guide/ch-sumo>`
delayed the first visible speed change when braking began.

**Check the difference.** The extra 400 ms of braking in ``MultiEvent``
accounts for 4.5 m/s² × 0.4 s = 1.8 m/s. The observed difference
is 10.545 − 8.745 = 1.800 m/s. This calculation works here because both runs
use the same steady braking rate. The :doc:`road studies
</showcases/wireless/itsg5/doc/road-studies>` explore other responses.

Awareness and merging
---------------------

In the braking example the rear car relies on warnings from other
cars. Could a roadside sensor detect someone independently of
their radio reports? The `awareness
experiment <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/awareness/README.md>`_
lets us compare two ways to observe the same pedestrian. The pedestrian
starts sending reports at 0.1 s. A roadside sensor first detects the
pedestrian at 3.8 s. The 3.7 s difference includes the time until the
sensor can see and sample the pedestrian. Treating it as a radio delay
would give a misleading result.

In the `merge experiment <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/merge/README.md>`_,
a car on the main road uses a ramp car's position and speed reports to
make room. Does letting the ramp car cross first save it any time?

* In ``Control``, the main road car crosses at 9.6 s and the ramp car at 11.3 s.
* In ``Cooperate``, the ramp car still crosses at 11.3 s. The main road
  car crosses at 16.0 s, a delay of 6.4 s.

The crossing order changes. The ramp car gains no time, and the actual
gap is 16.0 − 11.3 = 4.7 s, short of the 8 s target. Measuring both
journeys keeps us from mistaking a change in order for a faster trip.

Return to the rear car in :doc:`ch-failures`. This time a monitor
sees a command and the actuator stays silent. Where should we look next?
