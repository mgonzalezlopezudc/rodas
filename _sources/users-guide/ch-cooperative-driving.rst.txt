.. _ug:cha:cooperative-driving:

.. _cooperative-driving-applications-and-connected-vehicle-studies:

11. Measuring the effect on traffic
===================================

.. figure:: figures/landscapes/cooperative-driving.webp
   :alt: An ambulance sends its position to a roadside controller as it
         approaches a green light. A car waits on the side street.
   :align: center
   :width: 100%

Start a replay just before the front car sends its warning. This
time, let the rear car receive the packet and ignore it. Does it
still slow down?

It might. SUMO already makes a driver respond to the gap to the car
ahead, to traffic signals and to lane changes. **Cooperative driving**
adds another source of information. A car can learn about braking
farther up the line before the driver immediately ahead reacts.
The question for an experiment is how much that information changes
the journey.

Make two runs with the same initial traffic. Deliver the warning in
both and enable the response in only one. Compare the speed histories
up to and after the warning. A third run without delivery helps
distinguish a lost packet from one the application ignored. Once a
driver reacts, expect the runs to diverge. The changing gap can even
alter the radio path of the next message.

.. _ug:sec:coop:eebl:

How far does the vehicle travel while waiting?
----------------------------------------------

Electronic brake lights let a vehicle announce braking over the radio.
To relate delay to distance, suppose a car keeps speed :math:`v` for
:math:`t_{\text{react}}` seconds and then brakes with constant
deceleration of magnitude :math:`a_{\max}`. Its stopping distance is

.. math::

   d_{\text{stop}} = v \cdot t_{\text{react}} + \frac{v^2}{2 a_{\max}}

The first term is the distance traveled while waiting. The second
is the distance traveled under braking. This calculation assumes a
level road, constant speed during the wait and constant deceleration
to rest. It does not model a leading vehicle or SUMO's car-following
behavior. At 30 m/s, another 100 ms
of waiting adds 3 m to the first term.

.. admonition:: Exercise · Does the rear car lose 1.5 m?

   In our three-car study the rear car was traveling at 15 m/s.
   The first lower speed sample came 100 ms later in ``DomainLate``
   than in ``DistributedLate``. Can we infer that the gap to the car
   ahead shrank by an extra 1.5 m?

   **Check the quantity.** At constant speed the rear car travels
   1.5 m in 100 ms. The car in the other run also travels during
   those 100 ms, and the car ahead moves too. To calculate clearance,
   use both trajectories in each run, the initial gap and consistent
   vehicle reference points.

Our timing result establishes when the measured speed first changed.
To compare stopping distances we would also need to follow the cars
through the rest of the maneuver.

Follow a brake warning
~~~~~~~~~~~~~~~~~~~~~~

To design the control run, locate the decision you want to switch
off. Work forward from the warning source.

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

Imagine approaching a red light 60 m away. The next phase change
is advertised for six seconds from now. There are two ways to alter
the encounter. You can advise the car to approach more slowly, or
you can ask the controller to change the lights.

**Speed advice** uses the lane map from :ned:`MapemService` and the
phase and timing information from :ned:`SpatemService`.
:ned:`IntersectionObservationApp` finds the signal governing the
vehicle's movement. For a fresh red indication it divides the distance
by the time to the earliest advertised change. In our example that
gives 10 m/s. If this is lower than the configured approach speed,
the application requests a speed cap. The next phase might still
leave this movement at red.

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

So far we have looked at a single follower. Now let each vehicle
pass information to the next. A **platoon** is a line of vehicles
traveling together. The **time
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

Pause a crossing simulation when the first pedestrian steps into
the road. Can the approaching car hear the person in the picture?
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

From the first warning to the road
-----------------------------------

We can now answer the opening question. Moving the command onto the
domain controller's path delayed actuation by 2.66 ms in the late
comparison. That small change moved the request past a traffic update,
so the first lower speed appeared 100 ms later. Move the warning
to 810 ms and all three layouts reach the same update. The result
depends on the position of the warning within the cycle.

For a second request competing at the same junction, compare
:doc:`the two ambulances </design-guide/ch-infrastructure>`. For two
warnings inside one car, decide :doc:`which request survives
</design-guide/ch-cooperation>`.

Carry three questions into the labs. What does the receiver know?
What can it do with that information? Where would you measure the
effect?

Start with the door lock. In the first chapter on LIN, a switch
waited for a poll. Now the computer at the other end may be asleep.
Watch what happens between the driver's request and the first reply.
If you want to stay with braking, jump to the :doc:`five communication
experiments </showcases/automotive/communications/doc/index>`.
The first asks how to warn a car about a rider who carries no radio.
