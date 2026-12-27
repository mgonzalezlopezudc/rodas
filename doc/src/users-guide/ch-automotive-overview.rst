.. _ug:cha:automotive-overview:

Automotive and Vehicular Communications
=======================================

.. figure:: figures/landscapes/automotive-overview.webp
   :alt: A braking car sends a wireless warning to the car behind it. A cutaway
         shows the link from a controller to a wheel.
   :align: center
   :width: 100%

Three cars are traveling at 15 m/s. At 898 ms the front car sends
a braking warning to both followers. At 900 ms the rear car is
still doing 15 m/s. If you could open one packet capture to find out
why, where would you put the recorder?

A recorder beside the receiving antenna could tell you when the packet
arrived. A recorder beside the brakes could tell you when the car
delivered a command. Neither one measures speed. We need to follow the
warning as it changes form.

#. **On the road**, the front car announces an event. Other road users
   and roadside equipment can exchange information this way. The general
   term is **vehicle-to-everything (V2X)** communication.
#. **Inside the rear car**, an application interprets the event and
   produces a local command. An :term:`electronic control unit (ECU) <ECU>` is a
   computer that handles one or more vehicle functions. The command
   may cross several ECUs and a **gateway** that transfers data between
   networks.
#. **At the brakes**, an :term:`actuator` converts a command into physical
   action. In our experiment its model requests a speed change. A second
   simulator, Eclipse SUMO, advances the traffic in steps. We can now
   ask when the rear car first travels more slowly.

That last question will take us through the whole course. We begin
inside the rear car, then return to the radio link and the road. The
door switch, diagnostic tester and parking camera in the following chapters
let us isolate one mechanism at a time. They belong to separate
experiments. The :doc:`braking study <ch-automotive-platform>` shows
which networks actually carry the command.

.. _ug:sec:automotive:why-different:

What determines the delay?
--------------------------

Suppose you ran a dedicated wire from every sensor to every consumer.
A wheel speed sensor might feed a dashboard, a brake controller and a
maintenance tool. A shared bus lets all three listeners
use a single report. That can reduce the size of the **wiring
harness**, the bundle of cables running through the car. It also gives us a scheduling
problem. Who gets the next turn on the wire?

A switch in a door can wait for a controller to ask about it. That
is the idea behind the Local Interconnect Network (LIN). On the
Controller Area Network (CAN), a sender can compete as soon as the
bus is free. FlexRay can reserve a regular turn for a particular
sender. The same small payload can therefore spend very different
amounts of time waiting.

Now consider what happens when two updates arrive during that wait.
A dashboard may need only the most recent speed. A diagnostic tool
reading a block of memory needs every byte. Replacing the first update
with the second can improve the age of the displayed speed and ruin
the diagnostic transfer.

The consequences of a fault matter too. A **fail-safe** design enters
a specified safe state, perhaps by disabling a function. A
**fail-operational** design continues to provide the function under
specified faults. Sending a sample down two independent wires may
survive one broken wire. Both paths still depend on the sensor
producing the sample.

Vehicle wiring must also tolerate electrical noise and vibration.
Beyond the car the set of neighbors changes as vehicles pass. Direct
radio links let them exchange messages during a brief encounter without
first joining an access point.

.. _ug:sec:automotive:latency-budget:

Build a delay budget
--------------------

Draw a line from the transmission of one warning to the acceptance
of its command at the actuator. A **latency budget** allocates part of
the allowed time to each stage. Put the time spent encoding the command
under packing, the wait for the medium under access and the time spent
sending bits under wire. For one traversal of each stage we get

.. math::

   T_{\mathrm{path}} = T_{\mathrm{radio}} + T_{\mathrm{packing}}
   + T_{\mathrm{access}} + T_{\mathrm{wire}} + T_{\mathrm{gateway}}
   + T_{\mathrm{CPU}} + T_{\mathrm{actuator}}

Use the equation as a checklist. Count a second link's wait and
transmission separately if the command crosses two links. At a fork,
follow the branch that operates the brakes. A copy sent to a display
in parallel adds no extra stage to that path.

.. admonition:: Exercise · Can a faster bus meet the deadline?

   Suppose the command waits 1 ms for access, occupies the wire for
   0.2 ms and needs 1 ms of processing. The deadline is 2 ms. Would
   doubling the bit rate suffice if the wait stayed the same?

   **Work it out.** The original three stages take 2.2 ms. Only the
   0.2 ms term halves, leaving 2.1 ms before we even count the radio
   or the actuator. Look for an earlier transmission opportunity or
   less processing work.

These numbers illustrate a budget. In a run, measure the variation
between messages (**jitter**) as well as the mean. The largest delay
you observe depends on which traffic patterns you try.

.. figure:: figures/automotive_latency_budget.png
   :align: center
   :width: 100%
   :alt: Several stages contribute to the elapsed time between a sensor reading and an actuator command.

   Follow the stages in panel A. Panel B relates the access and delivery
   mechanisms to familiar network concepts. The deadline is a design
   target to check against the measured delay.

.. _ug:sec:automotive:domains:

How are the computers connected?
--------------------------------

A vehicle's electrical and electronic (E/E) architecture describes how
devices, computers and cables are organized. Engineers often group
functions into **domains**. Body electronics operate doors and mirrors.
The powertrain controls propulsion. The chassis handles steering, braking
and suspension. Driver assistance combines sensor data. Infotainment and
diagnostics provide displays, media and access for maintenance.

Imagine tracing the cable from the front left wheel. Where does it
end, and which computer calculates the response?

1. In a **distributed** design a dedicated ECU near the sensor handles
   its data on a local bus.
2. In a **domain** design the chassis controller can process the readings
   from all four wheels together. A gateway passes data to other domains.
3. In a **zonal** design the wheel sensor shares a nearby gateway with
   other devices in the same part of the car, perhaps even a lamp.
   A high-capacity link, the **backbone**, carries the data to a central
   computer. The local cables may be shorter, while the central
   processor and the backbone now have to serve many functions.

.. figure:: figures/automotive_ee_evolution.png
   :align: center
   :width: 100%
   :alt: Controller layouts group vehicle electronics by individual function, related functions or physical location.

   Compare where the wires meet and where the processing occurs.
   These are example layouts. A vehicle can combine elements of all three.

.. _ug:sec:automotive:protocol-landscape:

Choose a model
--------------

For a first reading, work down the table in order. If you already have
a problem to investigate, use the last column to pick a measurement.
The distinction between bit rate and waiting time will come up at
every change of network.

.. figure:: figures/automotive_protocol_landscape.svg
   :align: center
   :width: 100%
   :alt: Comparison of vehicle networks by data rate and application.

   Read the vertical axis as a rate comparison. The horizontal axis gives
   a qualitative guide to scheduling. Actual delay depends on the
   configuration and competing traffic.

.. list-table:: Questions you can explore with RODAS
   :header-rows: 1

   * - Question
     - Model
     - First observation
   * - When does the door switch report a change?
     - :doc:`ch-lin`
     - Time to the next poll
   * - Which controller gets the bus first?
     - :doc:`ch-can`
     - Lost arbitration attempts and queue time
   * - How long did a controller wait before sending?
     - :doc:`ch-reading-results`
     - Queue departure and transmission confirmation
   * - Can a sample miss its reserved slot?
     - :doc:`ch-flexray`
     - Release time relative to slot assembly
   * - Does a large frame delay a command?
     - :doc:`ch-automotive-ethernet`
     - Queue gates and time already committed to transmission
   * - Can a client find and call a service?
     - :doc:`ch-someip`
     - Offer lifetime and reply timeout
   * - Does the command reach the actuator in time?
     - :doc:`ch-automotive-platform`
     - Processor, gateway and output delays
   * - When does a packet change a car's speed?
     - :doc:`ch-sumo`
     - Traffic steps before and after the request
   * - Who receives a road warning?
     - :doc:`ch-its-g5`
     - Forwarding hops and local acceptance
   * - Who benefits from a response?
     - :doc:`ch-cooperative-driving`
     - Trips with and without the intervention

.. _ug:sec:automotive:icons-and-reading-path:

Follow a first experiment
-------------------------

If you have run the :doc:`installation example </README>`, keep its
results. In :doc:`ch-reading-results` we will use the sending ECU's
queue and controller to account for every microsecond of its first
diagnostic frame. The :doc:`CAN arbitration showcase
</showcases/can/arbitration/doc/index>` then adds a fourth sender.

If you want to inspect a complete command first, open the
:doc:`connected braking replay </showcases/wireless/itsg5/doc/road-studies>`.
For the code behind a single frame, see :doc:`/developers-guide/ch-can`.

.. _ug:sec:automotive:icon-legend:

Visual Conventions and Qtenv Automotive Icons
---------------------------------------------

Look at the module name as well as the icon. A car can represent a
mobile radio station or a group of onboard controllers. The NED display
string selects the image. Some earlier diagrams use the
``images/automotive/realistic/`` set. The ``prism`` and ``original``
sets use the same names.

.. figure:: figures/automotive_icon_legend.svg
   :align: center
   :width: 100%
   :alt: Icons identify components such as sensors, controllers, gateways and actuators in a vehicle network.

   Use the icons to locate a sensor, a controller, a gateway and the
   device that receives a command.

For example, ``@display("i=automotive/realistic/gateway;is=s")``
selects a small gateway icon in a NED module. RODAS also provides
module-specific icons under ``images/rodas/``.

Our first timing experiment starts with the passenger pressing a
:doc:`window switch <ch-lin>`. The report fits in a few bytes.
Before calculating transmission time, find out who is allowed to
start the exchange.
