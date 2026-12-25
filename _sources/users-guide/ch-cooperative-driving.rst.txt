.. _ug:cha:cooperative-driving:

Cooperative Driving Applications and Connected Vehicle Studies
==============================================================

.. figure:: figures/openings/matched-runs.svg
   :alt: Two runs start with the same warning. The gap between cars is larger in the illustrated run with the response enabled.
   :align: center
   :width: 100%

   The two gaps illustrate one possible outcome. Compare them at the
   same time after the warning.

A following car slows down shortly after receiving a warning. Would
it have slowed down anyway? SUMO already models following distance,
signals and lane changes. A useful experiment separates the effect of
the message from the response of the traffic model.

Start with a run in which the packet arrives and the application acts.
Repeat it with the same traffic and the response disabled. A third run
without delivery can help distinguish a radio failure from a decision
to ignore a received message. A change in the gap between the cars
also changes the radio path for later messages.

.. _ug:sec:coop:eebl:

How far does the vehicle travel while waiting?
----------------------------------------------

Electronic brake lights let a vehicle announce braking over the radio.
To relate delay to distance, suppose a car keeps speed :math:`v` for
:math:`t_{\text{react}}` seconds and then brakes with constant
deceleration of magnitude :math:`a_{\max}`. Its stopping distance is

.. math::

   d_{\text{stop}} = v \cdot t_{\text{react}} + \frac{v^2}{2 a_{\max}}

At 30 m/s, another 100 ms of waiting adds 3 m before braking begins.
This calculation concerns one vehicle. To measure clearance between
two vehicles, account for the initial gap and both trajectories.
A shorter radio delay may leave the first affected SUMO step unchanged.

Follow a brake warning
~~~~~~~~~~~~~~~~~~~~~~

1. :ned:`EmergencyBrakeApp` starts a scripted braking event and asks
   :ned:`DenmService` to issue a road warning (DENM, cause 99, subcause 1).
   It can use recent position reports (CAMs) from a designated follower
   to adjust repetitions on a straight road.
2. The receiving service identifies each event by the originating station
   and sequence number. A repetition of one event and a warning from
   another vehicle have different implications. If two hazards are active,
   cancelling one can leave the other in force.
3. For a direct traffic response, :ned:`DenmHazardResponseApp` asks
   :ned:`SumoMobility` for a speed. The
   :doc:`platform study <ch-automotive-platform>` follows a separate
   path through :ned:`BrakeCanApp`, a numbered command, the on-board
   network and a brake actuator.

.. _ug:sec:coop:intersections:

At a junction, change the speed or the light?
---------------------------------------------

**Speed advice** changes the car's approach. :ned:`MapemService` sends
the lane map. :ned:`SpatemService` sends signal phase and timing.
:ned:`IntersectionObservationApp` identifies the relevant movement.
For a fresh red indication it divides the remaining distance by the
time until the earliest advertised phase change. It requests a speed
cap if the result is below the configured approach speed. A change of
phase can still leave this movement at red.

**Emergency priority** changes the signal program's progression.
:ned:`CorridorPriorityApp` recognizes a designated emergency vehicle's
position report. It can ask a controller to end the side-road green
early by entering the existing yellow phase. SUMO retains the clearance
interval. Measure the emergency vehicle's trip and the extra wait for
cross traffic. The :doc:`junction studies </showcases/wireless/itsg5/doc/road-studies>`
show both outcomes.

.. _ug:sec:coop:platooning-merge:

Following another car and making room to merge
----------------------------------------------

A **platoon** is a line of vehicles traveling together. The **time
headway** is the interval between consecutive vehicles passing the same
point. :ned:`CooperativeCruiseControl` uses a predecessor's fresh
position and speed reports to adjust the follower's target on a straight
road. SUMO still constrains acceleration and spacing.

To study **string stability**, introduce a speed disturbance at the
front and measure whether it grows or shrinks from one follower to the
next. Check the age of the last report at each vehicle. Receiving a
message alone tells you little about the stability of the response.

In ``examples/automotive/merge`` the mainline vehicle uses
:ned:`CooperativeMergeApp` to delay its arrival behind a designated
ramp car. The approaches run approximately straight toward increasing
x. In the recorded ``Cooperate`` run an 8 s target produced a 4.7 s
separation. Check the actual crossing times, minimum speeds and order.
SUMO still decides who may change lanes.

.. _ug:sec:coop:vru-shadowing:

Pedestrians and moving obstacles
--------------------------------

A pedestrian icon can represent an unequipped person. To send a beacon,
the person needs a host and radio. Compare ``PedestrianMarkers``,
``PedestrianBeacon`` and ``PedestrianBeaconNoDelivery`` in the
:doc:`crossing example </showcases/mobility/sumo/doc/index>`.

An unequipped vehicle can still obstruct a radio path.
:ned:`SumoPhysicalEnvironment` updates the geometry of each car and
:ned:`SumoCoverageProbe` measures received power over a grid. The
:doc:`coverage study </showcases/wireless/itsg5/doc/road-studies>` separates
this geometric effect from contention and packet loss.

.. _ug:sec:coop:methodology:

How to compare runs
-------------------

* **Pair the inputs.** Keep the routes, starting positions, traffic
  demand and seed sets fixed while changing one policy. Verify that
  road users and offered packets match up to the intervention. After
  a response their trajectories may legitimately differ.
* **Vary the timing.** Move the incident across a traffic step and a
  bus cycle. Report radio delay, actuator delay and first speed change
  separately. A finer SUMO step can also change the traffic itself.
* **Include failures.** Count generated warnings, transmissions,
  acceptances and reactions. If a car never reacts, record that outcome
  separately from delays among cars that do react.
* **Choose the comparison unit.** For a trip study, compute the change
  within each matched pair of runs. Vary traffic and radio conditions
  across independent pairs. Repeating one deterministic run checks
  reproducibility but gives no estimate of variation across roads.

.. _ug:sec:coop:next:

Find the responsible module
---------------------------

For a missing or late response, trace the
:doc:`radio path </developers-guide/ch-its-g5>`, then the
:doc:`in-vehicle command </developers-guide/ch-automotive-extensions>`
and the :doc:`traffic update </developers-guide/ch-sumo>`.
