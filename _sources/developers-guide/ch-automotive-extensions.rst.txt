.. _dg:cha:automotive-extensions:

.. _lin-some-ip-automotive-gateways-ecu-scheduling-and-visualizers:

31. Gateways, processors and services
=====================================

.. figure:: figures/landscapes/dev-automotive-extensions.webp
   :alt: A cutaway traces a command through two controllers toward the front
         wheel, where the brake caliper is visible between the spokes.
   :align: center
   :width: 100%

The electronic control unit (ECU) finishes on time, yet the brake command
arrives late. If the FlexRay controller has already chosen the payload for its
slot when the gateway writes the command, the new value may wait nearly a full
cycle.

Compare the ECU's completion time with the gateway's output and the
actuator's arrival time. For the network setup, see
:doc:`/users-guide/ch-automotive-platform`. For the radio and traffic
response, see :doc:`/users-guide/ch-cooperative-driving`.

.. figure:: figures/openings/dev-command-trace.svg
   :alt: The processor finishes its job and the gateway forwards the command. The trace shows a wait before the bus slot opens.
   :align: center
   :width: 100%

Two smaller examples will help us isolate where a wait begins. In
LIN, a device waits for a scheduled poll. In SOME/IP, a client may
have to discover a service before it can call it. These are separate
experiments. When we return to the brake command, follow the gateway
and processor without adding either wait to the trace.

.. _dg:sec:autoext:lin:

Follow a LIN schedule slot
--------------------------

The Local Interconnect Network (LIN) has one master. In
``src/rodas/linklayer/lin/``, :cpp:`LinBus` plays both the master and
the shared wire. Start here if a header is missing. Start at the
publishing :cpp:`LinNode` if a header appears without a response.

1. :cpp:`LinSchedule` reads :par:`frameIds` and :par:`dataLengths` or an
   XML :par:`schedule`. Check the slot duration against both the configured
   wire time including :par:`responseDelay` and 1.4 times the nominal time.
   For *n* data bytes, the nominal time is
   :math:`[34 + 10(n+1)]/\mathrm{bitrate}`. The extra byte is the checksum.
2. The master emits ``linHeader`` with the protected identifier (PID),
   the six-bit frame ID plus two parity bits. The publisher draws on
   :par:`data`, timestamped :par:`dataUpdates` or packets on :gate:`dataIn`.
   For an event-triggered header, several publishers may have new data.
   Each puts its own unconditional frame's PID in byte zero.
3. If two publishers answer together, inspect the collision and the
   resolver schedule. It polls the individual frames separately. A
   missing response and an invalid checksum take different error paths.
4. Only a valid frame reaches ``linFrame`` and the bus ports at frame
   completion. ``LinFrame.h`` contains the parity and checksum helpers.
   See :doc:`/users-guide/ch-lin` for the frame layout and wakeup example.

.. _dg:sec:autoext:someip:

Separate discovery from a method call
-------------------------------------

:cpp:`SomeIpApp` in ``src/rodas/applications/someip/`` uses one UDP
socket for service discovery and another for remote procedure calls
(RPCs). An offer tells a client **where** to send a request and **how
long** that information remains valid.

* ``discoverySocket`` binds to :par:`discoveryPort` (30490 by default).
  Follow ``FindService`` and ``OfferService`` here, including multicast
  discovery. ``SomeIpMessage.h`` handles the 16-byte big-endian header
  and single-entry discovery messages with an IPv4 endpoint option.
* ``methodSocket`` binds to :par:`localPort` (default 30500). Match a
  request to its response here. In the ``Echo`` example the two calls
  each took 11.94 µs. A discovery exchange measures a different interval.
* Check the offer expiry timer as well as :par:`rpcTimeout`. A pending
  request can fail when its offer expires. In ``ExpireDuringCall``,
  one call timed out and a second was still pending at the end of the run.
  A pending call has no measured completion time.

The application cancels timers on stop or crash. Follow the
:cpp:`ApplicationBase` lifecycle when adding timers or sockets.
See :doc:`/users-guide/ch-someip` for the client and provider settings.

.. _dg:sec:autoext:gateway-ecu:

Trace a command through the ECU and gateway
-------------------------------------------

In ``src/rodas/applications/automotive/``, start with the command's
serial number. Use it to match the job the ECU ran to the value the
gateway wrote.

* In ``vehicle/BrakeCommand.h``, an eight-byte snapshot carries a serial
  number, generation time in milliseconds, validity in milliseconds and
  the requested deceleration. A separate flag records whether an
  action was withdrawn. In :doc:`the two-warning example
  </design-guide/ch-cooperation>`, command 3 carries the cancellation
  flag and still requests 4.5 m/s². The other warning remains active.
  Add the validity to the generation time to recover the expiry.
* In ``gateway/AutomotiveEcu.cc``, lower priority numbers run first.
  Jobs at the same priority run in arrival order. Preemption saves the
  remaining execution time. Background work, including work triggered
  by ``linFrame``, occupies the CPU without creating a foreground packet.
  A missed deadline emits ``ecuDeadlineMissed`` and work can continue.
  Check the separate output queue (:par:`outputCapacity`, :par:`outputTime`)
  if the CPU finished promptly but the packet left late.
* :cpp:`CanGateway` derives from :cpp:`FlexRayDemoApp`. Trace a packet
  from :gate:`canIn` through the service queue (:par:`capacity` and
  :par:`processingTime`). Check for an outage from :par:`outageStart` up
  to, but excluding, :par:`outageEnd`. In the dual-output example, service
  completion produces an Ethernet copy (EtherType ``0x88B5``) and writes
  the FlexRay transmit buffer. A later write can replace that value before
  the slot opens. A retained value can appear in several cycles.

For a delivery time, follow the branch that drives the actuator.
:cpp:`BrakeActuator` reads FlexRay. :cpp:`BrakeCommandSink` handles the
Ethernet or CAN path. Compare the monitoring branch separately as in
:doc:`/users-guide/ch-automotive-ethernet`.

.. _dg:sec:autoext:visualizers:

Match events on the canvas
--------------------------

The Qtenv visualizers listen to simulation signals. Keep observation
separate from scheduling when adding a display.

* :cpp:`AutomotiveBusCanvasVisualizer` selects modules with
  :par:`moduleFilter` and highlights bus activity.
* :cpp:`AutomotiveEventChainCanvasVisualizer` follows a warning even
  when an application creates a new packet. The packet tree ID ends
  at that boundary. Use ``brakeCommandSerial``, the generation time and
  serial number of the snapshot, and the ECU job ID to connect the stages.
* :ned:`ItsPacketExchangeCanvasVisualizer` gives awareness messages,
  warnings, intersection maps and traffic signal updates separate histories.
  Frequent awareness messages therefore leave rare warnings visible.

.. _dg:sec:autoext:python:

Prepare a simulation from vehicle description files
---------------------------------------------------

Choose the importer in ``python/rodas/automotive/`` by what the source
file defines. Check one decoded value or one slot assignment before
interpreting the full run.

* ``dbc.py`` reads CAN message (``BO_``) and signal (``SG_``) definitions
  for :ned:`CanSignalApp`. Check bit order, signedness, scale and offset
  if the right bytes give the wrong physical value.
* ``ldf.py`` packs signals from a LIN Description File. Unused bits are
  set to one, so a signal value of zero can produce nonzero bytes.
* ``fibex.py`` follows output ports and frame assignments in a FIBEX
  network description. It combines the channel, slot, base cycle and
  repetition with a FlexRay cluster template and computes the 11-bit
  header CRC. A slot number alone cannot tell you in which cycles the
  controller may transmit.


Follow identity through conversion
----------------------------------

Recall the actuator and monitoring paths in
:doc:`the vehicle platform </users-guide/ch-automotive-platform>`.
The monitor receives a copy over :doc:`switched Ethernet
</users-guide/ch-automotive-ethernet>`. How can you match it to the
command sent to the actuator? The `gateway declaration
<../ned/rodas.applications.automotive.gateway.CanGateway.html>`__ exposes
``processingTime`` and queue capacity. Follow service completion in the
`gateway handler <../cpp/CanGateway_8cc.html>`__ and the command layout in
``BrakeCommand.h``.

.. list-table:: One command, two outputs
   :header-rows: 1
   :class: observation-table

   * - Stage
     - Observation
   * - Arrival
     - The gateway admits the CAN packet or drops it if the queue is full.
   * - Service completion
     - The gateway writes the FlexRay buffer and sends the Ethernet copy.
   * - Slot boundary
     - The FlexRay controller selects the buffered value for this slot.
   * - Reception
     - Check the command at each destination. The monitor can receive
       its copy before the actuator.

The command serial and generation time are carried in the command snapshot.
They identify the same demand across conversions. The packet tree ID can
connect packet copies but cannot by itself cross an application boundary that
creates a new packet. The event-chain visualizer also uses the ECU job ID to
associate processing with the command. A repeated FlexRay buffer can appear
in multiple cycles, so a frame count is not a count of distinct demands.

**Exercise.** Increase the gateway ``processingTime`` from its default 0 s
while keeping inputs and the FlexRay schedule fixed. Predict the effect on a
command completed just before slot assembly.

**Answer.** Service completion moves later. If it crosses the assembly
boundary, that command waits for a later eligible slot. If it does not, the
slot need not change. A longer service time can also cause queueing or drops
under load, so inspect admission and completion as well as the actuator.
The snapshot's serial and generation time should still match across the
conversion. A mismatched serial or an output before service completion would
contradict the intended path.

The actuator has accepted a command. When can you see the vehicle
slow down? :doc:`ch-sumo` follows the command into the traffic simulator.
