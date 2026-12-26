.. _ug:cha:automotive-platform:

Gateways, ECU scheduling and brake commands
===========================================

.. figure:: figures/landscapes/automotive-platform.webp
   :alt: A gateway above the front wheel routes a brake command along two paths.
         The highlighted gold path leads to the brake actuator.
   :align: center
   :width: 100%

Pause the simulation at 813 ms. The Ethernet monitor has a copy of the
brake command. In one run the actuator has it too. In another, a cut
wire has left it waiting. Both runs look the same from the monitor.

Start with ``Domain`` in ``examples/automotive/platform``. The following
car receives a wireless warning. Trace its numbered command through the
Controller Area Network (CAN), a processor and a gateway. The gateway
sends a copy over Ethernet to the monitor and writes another to a
scheduled FlexRay slot. **Only the FlexRay copy drives the actuator.**
Even on a healthy link, that copy may have to wait for its slot.

.. _ug:sec:platform:gateway:

What happens at the gateway?
----------------------------

A gateway receives a frame on one network and passes its data to another.
Suppose it processes samples 41 and 42 before the next FlexRay slot.
On Ethernet the gateway creates two packets. In a FlexRay buffer, 42
replaces 41 before transmission. If the buffer is configured for
continuous transmission it can send 42 again in the following cycle.

:ned:`CanGateway` accepts eight-byte Classical CAN base frames. Each
route identifies the output or outputs for a CAN identifier. In the
example below, ``0x100`` updates slot 3 on both channels and sends an
Ethernet copy with EtherType ``0x88B5``. ``0x200`` goes only to Ethernet.
The FlexRay schedule must assign the gateway the requested slot.

.. code-block:: xml

   <routes>
     <route canId="0x100" slot="3" channels="AB" ethernet="true"/>
     <route canId="0x200" ethernet="true"/>
   </routes>

To find out why a frame went missing, follow it in order.

#. Check when the frame arrived. During an outage, ``gatewayOutageDropped``
   counts new arrivals from :par:`outageStart` up to but excluding
   :par:`outageEnd`. The gateway continues processing earlier arrivals.
#. Check :par:`routes`. The gateway counts unmatched identifiers and
   unsupported frame formats in ``gatewayRejected``. It also rejects a
   frame that needs FlexRay before that output has started. An empty
   table selects the default route from ``canId`` to ``gatewaySlot``
   on channel A and to Ethernet.
#. Check the queue. Each frame takes :par:`processingTime` to process.
   :par:`capacity` counts waiting frames and the one in service. A full
   queue increments ``gatewayOverflowDropped``. Use ``-1`` for no limit.
#. Compare ``gatewayIngressDelay`` (packet creation to arrival, if the
   creation time is available) with ``gatewayResidenceTime`` (arrival to
   forwarding). A ``gatewayForwarded`` event tells you that the gateway
   wrote the outputs. Check each receiver separately.

On Ethernet, :ned:`GatewayPayloadVerifier` checks the padded length and
zero padding. It can also check an expected constant byte. In ``Domain``,
the command bytes vary, so ``expectedByte = -1`` disables the constant
check. Compare the logged eight bytes with the actuator's copy on
FlexRay. For a general signal experiment, :ned:`SignalFlexRayReceiver`
can report the slot payload.

.. _ug:sec:platform:ecu:

Can the processor meet its deadline?
------------------------------------

An electronic control unit (ECU) may run several jobs on one processor.
A **release** is the instant work becomes ready. A **relative deadline**
is the allowed time after release to finish the computation. A lower
priority number gives a job precedence over other waiting jobs. Jobs
with the same priority run in order of arrival.

In ``examples/automotive/ecu``, the processor starts a 6 ms background
job at time zero. A 2 ms foreground job arrives at 2 ms. Its relative
deadline is 2 ms, so it must finish at 4 ms. Sending its result takes a
further 0.5 ms on a separate output.

.. figure:: figures/automotive_gateway_ecu_platform.png
   :align: center
   :width: 100%
   :alt: A command can wait first for processor time and then for a scheduled network transmission.

   Panel A locates the processor on the command path. In panel B both
   runs have 8 ms of work. Compare when the foreground job finishes.

* In ``Preemptive``, the new job interrupts the background job. It
  completes at 4 ms and leaves the output at 4.5 ms. The background
  job resumes and finishes at 8 ms, missing its own 7 ms deadline.
* In ``Nonpreemptive``, the background job runs to 6 ms. The foreground
  job finishes at 8 ms and leaves at 8.5 ms.

Configure :ned:`AutomotiveEcu` like the first run. Background jobs can
also arrive on ``backgroundIn`` or through a subscription to ``linFrame``
using ``backgroundSignalSourceModule``. They consume CPU time without
producing an outgoing packet.

.. code-block:: ini

   *.ecu.executionTime = 2ms
   *.ecu.deadline = 2ms
   *.ecu.priority = 0        # smaller number = higher priority
   *.ecu.preemptive = true
   *.ecu.outputTime = 0.5ms
   *.ecu.capacity = 16
   *.ecu.outputCapacity = 16

   # A periodic background job starts at time zero.
   *.ecu.backgroundExecutionTime = 6ms
   *.ecu.backgroundDeadline = 7ms
   *.ecu.backgroundPriority = 1
   *.ecu.period = 20ms

Measure ``ecuResponseTime`` from release to CPU completion and
``ecuLatency`` from release to output departure. A missed deadline emits
``ecuDeadlineMissed`` while work continues. If no output arrives, check
``ecuDropped`` for full buffers and ``ecuAborted`` for a shutdown or crash.

In the platform example, a brake job can interrupt work from the Local
Interconnect Network (LIN), a bus used here for door and mirror data.
The baseline ``Domain`` run has no LIN load. ``DomainLoad`` adds that work,
but the processor happens to be idle when the brake command arrives.

.. _ug:sec:platform:databases:

How do frame bytes represent a physical quantity?
-------------------------------------------------

A **signal** here means a physical quantity encoded in a frame, such
as speed in km/h. A database specifies its bit positions, byte order,
scale and offset. The receiver reconstructs the value using

.. math::

   \text{physical\_value} = \text{raw\_integer} \times \text{factor} + \text{offset}

For example, 54 km/h with a scale of 0.05 km/h per count and zero
offset gives 1,080 counts (``0x0438``). In a two-byte field that value
is ``38 04`` in little-endian order and ``04 38`` in big-endian order.
For a field spanning only part of a byte, also check the start bit and
the database's bit-numbering convention.

.. figure:: figures/automotive_signal_packing_and_gateway.png
   :align: center
   :width: 100%
   :alt: A signal occupies selected bits in a message. The gateway maps incoming data to outgoing networks.

   In panel A, follow one value through the two byte orders. Distinguish
   unused bits within the signal payload from the padding added by
   Ethernet. In panel B, count how many values survive on each output
   when a second update arrives before the next FlexRay slot.

Choose a Python helper in ``python/rodas/automotive/`` based on what
your file describes.

* **CAN or CAN FD messages (DBC).** ``rodas.automotive.dbc`` reads
  message and signal definitions, including byte order, signedness,
  scale and offset. Use it to encode or decode payloads and to
  generate a :ned:`CanSignalApp` layout.
* **LIN frames (LDF).** ``rodas.automotive.ldf`` reads a subset of
  LIN Description File syntax. It packs samples into frames and sets
  unused bits to one.
* **FlexRay schedules (FIBEX).** ``rodas.automotive.fibex`` converts
  output ports and frame timing into XML for
  :ned:`FlexRayClusterConfiguration`. The schedule identifies the slot,
  the first cycle and how often the frame repeats.

Try ``examples/automotive/signals``. Give :ned:`CanSignalApp` a
``signalLayout`` and a list of time-stamped values in ``signalUpdates``.
Compare each input with the corresponding ``signalReceived<FieldName>``
signal at the receiver. Check the transmitted bytes too. A sender
and receiver using the same incorrect layout can still agree.

.. _ug:sec:platform:comparison:

Where does the car process the command?
---------------------------------------

Run ``Distributed``, ``Domain`` and ``Zonal`` in
``examples/automotive/platform``. In each run the rear station accepts
a wireless warning and :ned:`BrakeCanApp` sends a frame with identifier
``0x100`` over :ned:`CanBus`. The layouts differ in where they place
:ned:`AutomotiveEcu` and how its result reaches the brakes.

* **Distributed.** A local ECU runs beside the brake actuator.
  :ned:`VehicleCommandAdapter` extracts the CAN payload for the ECU,
  which hands the result directly to :ned:`BrakeCommandSink`.
* **Domain.** A controller groups work by function, here braking.
  :ned:`CanGateway` puts its result in FlexRay slot 3, available every
  5 ms. :ned:`BrakeActuator` reads that slot. A separate Ethernet link
  carries the diagnostic copy.
* **Zonal.** A zone groups devices by location. An adapter in the front
  left zone forwards the CAN payload over 100 Mbit/s Ethernet to a
  central ECU. A second adapter sends the result to the front right
  zone over a scheduled Ethernet link. Its gate alternates between
  0.5 ms closed and 0.5 ms open. :ned:`BrakeCommandSink` acts on the
  received payload. In ``ZonalLoad``, :ned:`LinTelemetry` also sends
  body data from two rear zones to the central ECU as background work.

Each eight-byte command contains a serial number, generation time,
remaining validity and current braking demand or withdrawal. The
actuator can recover the current demand from a newer command even if
an intermediate update was overwritten. It cannot reconstruct the
history of the missing updates.

When do a few milliseconds matter?
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The traffic simulator updates the cars every 100 ms in these runs. Read
the two actuator columns as **elapsed time** since the warning. The last
column gives the **simulation time** when the car first slowed down.

.. list-table:: Two warning times on the same road
   :header-rows: 1

   * - Layout
     - Actuator delay at 810 ms
     - Actuator delay at 898 ms
     - First decrease, early / late event
   * - Distributed
     - 1.484 ms
     - 1.486 ms
     - 1.000 / 1.000 s
   * - Domain
     - 2.146 ms
     - 4.146 ms
     - 1.000 / 1.100 s
   * - Zonal
     - 1.507 ms
     - 1.507 ms
     - 1.000 / 1.000 s

At each step the RODAS manager reads the cars' motion from the traffic
simulator (SUMO) before submitting queued speed requests. All three
layouts get the 810 ms warning to the actuator in time for submission at
900 ms. By then the manager has already read the speed at 900 ms. The
first sample that can change is the one at 1,000 ms.

Now run ``DistributedLate``, ``ZonalLate`` and ``DomainLate``. Follow
the 898 ms warning across the 900 ms boundary. Times below are absolute.

.. figure:: figures/automotive_brake_update_timing.svg
   :alt: Distributed and zonal commands arrive at 899.486 and 899.507 ms. Both cars slow to 14.955 m/s at 1,000 ms. The domain command arrives at 902.146 ms. That car first slows to 14.550 m/s at 1,100 ms.
   :align: center
   :width: 100%

   Read down each column. Blue marks the first submission of a speed
   request. Green marks the first lower speed sample. The clock labels
   give the simulation times. The vertical spacing shows event order.

At 1,000 ms the distributed and zonal cars have slowed to 14.955 m/s.
The domain car is still at 15 m/s because its actuator received the
command at 902.146 ms. A difference of less than 3 ms in arrival time
costs a full 100 ms step here. The delay depends on when the warning
arrives relative to traffic updates. See :doc:`ch-sumo` for the order
of operations.

.. _ug:sec:platform:visualizers:

Inspect a run in Qtenv
----------------------

Use :ned:`AutomotiveIntegratedCanvasVisualizer` or
:ned:`AutomotiveIntegratedMultiCanvasVisualizer` for the optional
automotive panels. Select the observation that answers your question.

* :ned:`AutomotiveBusCanvasVisualizer` shows recent CAN, LIN or FlexRay
  activity and highlights the sender.
* :ned:`AutomotiveEventChainCanvasVisualizer` follows one brake command
  across the radio, processor, gateway, actuator and traffic model.
* :ned:`ItsPacketExchangeCanvasVisualizer` draws accepted position
  reports, warnings, maps and signal timings in separate colors.
* :ned:`PacketExchangeCanvasVisualizer` matches application packet
  signals, for example the discovery and method exchanges in SOME/IP.

.. code-block:: ini

   # Enable live CAN bus status panel on AutomotiveIntegratedCanvasVisualizer
   *.visualizer.automotiveBusVisualizer.typename = "AutomotiveBusCanvasVisualizer"
   *.visualizer.automotiveBusVisualizer.displayBus = true
   *.visualizer.automotiveBusVisualizer.busType = "CAN"

   # Enable ITS-G5 Facilities arcs (CAM, DENM, plus intersection MAPEM/SPATEM)
   *.visualizer.packetExchangeVisualizer.typename = "ItsPacketExchangeCanvasVisualizer"
   *.visualizer.packetExchangeVisualizer.displayExchanges = true
   *.visualizer.packetExchangeVisualizer.displayIntersectionMessages = true
   *.visualizer.packetExchangeVisualizer.displayDelays = true

.. _ug:sec:platform:next:

Trace a missing command
-----------------------

Pause at 813 ms in ``DomainVisualized``, ``DomainOutageVisualized`` and
``DomainCutSingleVisualized``. Find the last successful observation.

* In the baseline, the Ethernet monitor and FlexRay actuator both have
  a copy.
* In the outage, the gateway drops the incoming command. Neither
  receiver has a copy.
* With the FlexRay branch cut, the monitor gets the command but the
  actuator does not. This is why the monitor alone cannot establish
  that the rear car will brake.

For the code that correlates events across protocols, see
:doc:`/developers-guide/ch-automotive-extensions`.
