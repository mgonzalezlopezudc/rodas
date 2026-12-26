.. _ug:cha:automotive-overview:

Automotive and Vehicular Communications
=======================================

.. figure:: figures/landscapes/automotive-overview.webp
   :alt: A braking car sends a wireless warning to the car behind it. A cutaway
         shows the link from a controller to a wheel.
   :align: center
   :width: 100%

The car ahead brakes. Your car receives the warning, but the brake
actuator is still waiting for a command. Where would you look for the
delay?

An **electronic control unit (ECU)**, a computer that handles one or
more vehicle functions, processes the warning. A **gateway** passes the
command from one network to another. An **actuator** turns it into
physical action. RODAS lets you measure how long the command spends at
each stage.

Communication **inside** a car connects sensors, computers and actuators.
**Vehicle-to-everything (V2X)** communication connects the car to other
vehicles, roadside equipment and other road users. A study can model
either part or join them, as in the braking example.

.. _ug:sec:automotive:why-different:

What determines the delay?
--------------------------

A door switch may have just one bit to report. A camera can keep a link
busy with a continuous stream. A brake command takes little space, yet
it may have the tightest deadline. Before choosing a network, work
through these questions.

* **When can a sender start?** On a shared bus, several devices use the
  same wires. CAN resolves simultaneous requests by priority. LIN polls
  devices in a fixed order. FlexRay reserves slots on a repeating timetable.
* **What does the receiver need?** A speed controller may need only the
  newest reading. A diagnostic transfer needs every byte. A gateway that
  replaces an older value works for the first task but can break the second.
* **What happens after a fault?** A fail-safe design can enter a safe
  state, for example by disabling a function. A fail-operational design
  must continue providing the function under specified faults. Two
  independent channels can help if one link fails. They cannot recover a
  sample that the sender never produced.

Other constraints affect the design. A wiring harness bundles the cables
running through a vehicle. Sharing a wire can reduce its size and weight.
Electrical noise and vibration influence the physical connections.
On the road, moving vehicles can enter and leave radio range quickly.
Direct radio communication avoids setting up an access point for every
encounter.

.. _ug:sec:automotive:latency-budget:

Build a delay budget
--------------------

Start the clock when the first car transmits its warning. Stop it when the
second car's brake actuator accepts the command. A **latency budget** sets out
how much of that time each stage can use. Add the durations of stages that run
in sequence. Where paths run in parallel, follow the one that controls the
actuator.

.. math::

   T_{\mathrm{path}} = T_{\mathrm{radio}} + T_{\mathrm{packing}}
   + T_{\mathrm{access}} + T_{\mathrm{wire}} + T_{\mathrm{gateway}}
   + T_{\mathrm{CPU}} + T_{\mathrm{actuator}}

For example, a 1 ms wait for the bus, 0.2 ms of transmission and 1 ms
of processing already use 2.2 ms. A 2 ms deadline is missed before
the remaining stages start. Measure the variation across messages
(**jitter**) as well as the average. A maximum observed in one run does
not establish a bound for all possible traffic.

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

Consider a sensor in the front left corner of the car.

1. In a **distributed** design a dedicated ECU handles that sensor on a
   local bus.
2. In a **domain** design a controller handles related functions from
   across the vehicle. A gateway carries data between domains.
3. In a **zonal** design the sensor connects to the nearest gateway,
   along with other devices in that part of the car. A backbone link
   carries data to a central computer. The local wiring can be shorter,
   but the central processor and shared links now carry more work.

.. figure:: figures/automotive_ee_evolution.png
   :align: center
   :width: 100%
   :alt: Controller layouts group vehicle electronics by individual function, related functions or physical location.

   Compare where the wires meet and where the processing occurs.
   These are example layouts. A vehicle can combine elements of all three.

.. _ug:sec:automotive:protocol-landscape:

Choose a model
--------------

Start with the quantity you want to measure. Bit rate affects how long
a frame occupies a link. The access rule determines how long the frame
has to wait before it can start.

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

Start with the :doc:`first run </README>`. In OMNeT++, a **network**
defines the simulated modules and connections in a NED file. A named
**configuration** in ``omnetpp.ini`` selects the network and assigns
parameters. A **run** selects one combination of parameter values and
random seeds. Qtenv shows the simulation on screen. Cmdenv runs it from
a terminal.

Follow the :doc:`CAN arbitration showcase </showcases/can/arbitration/doc/index>`
to compare a counter at the sender with one at the receiver. To follow
the same process in the code, use :doc:`/developers-guide/ch-can`.
For an experiment that crosses several networks, try the
:doc:`connected braking replay </showcases/wireless/itsg5/doc/road-studies>`.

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
