.. _ug:cha:automotive-ethernet:

Automotive Ethernet Backbones and Time-Sensitive Networking
===========================================================

.. figure:: figures/landscapes/automotive-ethernet.webp
   :alt: A stream of camera frames and a short brake command reach the same
         Ethernet switch as the car approaches a crossing.
   :align: center
   :width: 100%

A camera streams images to a central computer. A controller near
the same wheel sends a short, urgent update to that computer. These
devices have separate Ethernet links. Where could the camera possibly
delay the controller?

Trace both routes through the switch. They meet at the **egress
port**, the output leading to the central computer. At that port a
queue may already hold a camera frame, or the switch may have started
sending it. Priority can settle the first case. To understand the
second we need to know how long a transmission occupies the link.

Automotive Ethernet carries ordinary Ethernet frames over links
designed for vehicle wiring. The links that connect whole zones or
domains form the car's **backbone**. Time-Sensitive Networking (TSN)
gives us ways to schedule traffic as it crosses that backbone.

.. _ug:sec:autoeth:phy:

Which links share the wire?
---------------------------

The T1 family uses a single twisted pair. In the multidrop 10BASE-T1S
case several devices attach to the same pair. Physical Layer Collision
Avoidance (PLCA) assigns them turns. On a point-to-point full-duplex
link such as 100BASE-T1, two endpoints can transmit simultaneously.
Each knows its own signal and can subtract an estimate of its echo
to recover the signal from the other end.

The table describes physical technologies. For example, PAM3 uses
three amplitude levels and PAM4 uses four. The packet simulations here
use link rates and frame durations. They do not simulate voltage levels
or validate a cable design.

.. list-table:: Automotive Single-Pair Ethernet PHY family
   :header-rows: 1
   :widths: 17 17 15 21 30

   * - Standard
     - Speed & Duplex
     - Topology
     - Line Coding
     - Typical Vehicle Role
   * - **10BASE-T1S** (802.3cg)
     - 10 Mbit/s half-duplex (PLCA)
     - Multidrop bus (≤ 25 m)
     - 4B/5B + DME
     - Switchless zonal edge sensors, lamps, body I/O (:doc:`ch-10base-t1s`)
   * - **100BASE-T1** (802.3bw)
     - 100 Mbit/s full-duplex
     - Point-to-point (≤ 15 m)
     - 3B2T + PAM3 + echo cancel
     - Domain links, cameras, gateways, diagnostics
   * - **1000BASE-T1** (802.3bp)
     - 1 Gbit/s full-duplex
     - Point-to-point (≤ 15–40 m)
     - 80B/81B + RS-FEC + PAM3
     - Links from zones to a central computer, radar and lidar traffic
   * - **MultiGBASE-T1** (802.3ch)
     - 2.5 / 5 / 10 Gbit/s full-duplex
     - Point-to-point (≤ 15 m)
     - PAM4 + LDPC (shielded)
     - Sensor fusion and links between central computers

Switches can forward frames between links with different rates. If a
fast input feeds a slower output, the queue can grow even when neither
link experiences a collision.

.. figure:: figures/automotive_ethernet_phy_comparison.png
   :align: center
   :width: 100%
   :alt: Echo cancellation lets two endpoints share a pair. Preemption can shorten the guard time before an urgent frame.

   A shows how a receiver subtracts its own transmitted signal on a
   shared pair. B illustrates how interrupting a lower-priority frame
   can shorten the guard band. The two times depend on the assumed
   frame and fragment lengths.

.. _ug:sec:autoeth:why-tsn:

How long can a small command wait?
----------------------------------

Suppose the switch has just started sending a camera frame when
the brake command arrives. The payload alone takes

.. math::

   \frac{1{,}500 \times 8\ \mathrm{bits}}{100\ \mathrm{Mbit/s}}
   = 120\ \mathrm{\mu s}.

Without preemption, the command waits for the remaining bits. If
it arrives halfway through the payload, that leaves 60 µs of payload
plus the end of the frame and the required gap. The next switch can
impose another wait. For a route budget, include the full frame
overhead and the propagation and processing time at each hop.

This is the same blocking we saw on CAN. Here we can decide separately
at each output when to stop starting large frames so that the port will
be free for an urgent one.

.. _ug:sec:autoeth:tsn-pillars:

How TSN controls the wait
-------------------------

Draw a time window beside each output port on the route. If a
command leaves the first port just as the second window closes, it
may wait a full cycle there. The clocks, the offset between windows
and the frames already on the wire all matter.

.. figure:: figures/automotive_ethernet_tsn.png
   :align: center
   :width: 100%
   :alt: A sender uses two paths to a receiver. Gate schedules control access to switch ports along the way.

   Follow the copies along the two paths in panel A. At each output port,
   look for the interval reserved for urgent traffic.

* **Clock synchronization.** The generalized Precision Time Protocol
  (gPTP, IEEE 802.1AS) distributes a time reference. If two switches
  disagree about the start of a window, a frame can miss it at the
  second switch.
* **Scheduled traffic.** A time-aware shaper (IEEE 802.1Qbv) opens and
  closes a gate for each traffic class. A gate control list gives the
  sequence and length of the windows. A guard band leaves enough time
  for earlier traffic to finish.
* **Frame preemption.** IEEE 802.1Qbu and 802.3br let a link interrupt
  a preemptable frame at a permitted fragment boundary. A shorter guard
  band may then suffice. Account for the remaining fragment and overhead.
* **Credit-based shaping.** A queue earns credit while it waits under
  the configured rules and spends credit while it sends. This limits
  bursts from streams such as camera traffic.
* **Redundancy.** Frame Replication and Elimination for Reliability
  (FRER, IEEE 802.1CB) sends numbered copies over separate paths. A
  receiver accepts the first and discards duplicates. After a fault,
  delivery depends on the delay and availability of the surviving path.

.. _ug:sec:autoeth:inet:

Read the gate schedule on a switch
----------------------------------

Begin with one switch, so clock disagreement cannot explain a
delay. INET supplies :ned:`TsnDevice` for an endpoint and
:ned:`TsnSwitch` for a switch. In the example below, traffic has already been classified into
queues. Queue 1 carries urgent traffic and queue 0 carries background
traffic. Each queue has a :ned:`PeriodicGate`. The gates repeat a 1 ms
schedule on a single switch. For a route across multiple switches,
configure clock synchronization and coordinate their windows.

.. figure:: figures/ethernet-gate-schedule.svg
   :alt: Only queue 1 opens from 0 to 200 microseconds. Only queue 0 opens from 200 to 878. Both close for the last 122 microseconds.
   :width: 100%

   Read one row for each gate. From 878 µs to 1,000 µs both gates
   are closed. The next cycle starts with another 200 µs for queue 1.

Reproduce this schedule using the time-aware shaper example in stock
INET 4.8.0. After :doc:`activating RODAS </README>`, run the following
from the repository root. The command keeps the example's two queues
and initial gate states, then changes their durations and offset.

.. code-block:: sh

   out=$(mktemp -d)
   rodas --release -u Cmdenv -c TimeAwareShaping -r 0 \
       -f "$INET_ROOT/showcases/tsn/trafficshaping/timeawareshaper/omnetpp.ini" \
       --sim-time-limit=2.1ms --result-dir="$out" \
       '--*.switch.eth[*].macLayer.queue.transmissionGate[1].durations=[200us,800us]' \
       '--*.switch.eth[*].macLayer.queue.transmissionGate[0].offset=122us' \
       '--*.switch.eth[*].macLayer.queue.transmissionGate[0].durations=[322us,678us]'
   opp_scavetool export -F CSV-R -f 'name =~ "gateState:vector"' \
       -o "$out/gates.csv" "$out"/*.vec

In ``gates.csv``, find ``switch.eth[0].macLayer.queue``. A value of
one means open. Gate 1 opens at 0, 1,000 and 2,000 µs and closes
200 µs after opening. Gate 0 opens at 200 and 1,200 µs and closes
at 878 and 1,878 µs. A gate opening permits a transmission. It does
not tell you whether a packet was waiting.

.. admonition:: Exercise · Reconstruct the switch settings

   The diagram shows a guard of 122 µs. Why does the command close
   gate 0 for 322 µs? When can a new urgent frame that arrives at
   201 µs next use gate 1?

   **Read across the cycle boundary.** Gate 0 closes at 878 µs and
   remains closed through the next 200 µs reserved for gate 1. That
   makes 122 + 200 = 322 µs. The offset tells the gate that 122 µs
   have already elapsed at time zero. Gate 1 next opens at 1,000 µs,
   leaving our urgent frame waiting at least 799 µs.

Size the guard for the largest complete frame and link overhead in
your setup. This example measures the gates themselves. To see the
effect on delivery, follow :doc:`thirteen wheel samples
</showcases/automotive/communications/doc/ethernet>`. That experiment
uses its own windows and follows each sample all the way to an actuator.

.. _ug:sec:autoeth:next:

Explore the next layer
----------------------

In the :doc:`scheduled Ethernet lab </showcases/automotive/communications/doc/ethernet>`,
ask how every wheel sample can arrive and still miss its deadline. Then
look for the same gate in :doc:`the zonal layout </design-guide/ch-architecture>`.

The original INET branch gives more detail on :doc:`ch-10base-t1s`
and :doc:`ch-tsn`. We now know how an Ethernet frame can get to the
central computer. How does a program in the car find the right
computer and ask it for data? That is the job of
:doc:`service discovery <ch-someip>`.
