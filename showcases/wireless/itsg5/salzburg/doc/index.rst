Both had green in Salzburg
==========================

A car turns right across the path of a rider travelling straight ahead.
Both movements have a green light. In the recording the car crosses
first, while a simulation that holds the initial approach speeds constant
puts **the rider there first**. Use this encounter to examine whether a
rider report or a roadside warning can prompt the car to stop short.

Watch the recordings directly or use the :doc:`extended INET release
build </COMPATIBILITY>` with SUMO and Qtenv to step through the encounter.
For the commands below, source ``setenv`` at the RODAS root and change
to ``showcases/wireless/itsg5/salzburg``. The later Qtenv walkthrough
shows these steps explicitly.

.. raw:: html

   <style>
   .sz-pair {display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%, 16rem),1fr)); gap:1rem}
   .sz-pair figure {margin:0; min-width:0}
   .sz-pair figcaption {text-align:left}
   </style>

.. figure:: media/salzburg-encounter.mp4
   :class: controls no-scaled-link
   :width: 100%
   :alt: The recorded rider slows and crosses after the car. In a synchronized SUMO run the rider maintains speed and reaches the crossing first.

   **Watch the orange rider.** The two views start at the same instant.
   The clock measures time since the first observation. Playback slows
   and pauses at the crossing to make the order visible.

Try the :ref:`interactive replay <salzburg-player>`, compare
:ref:`direct rider reports <salzburg-d2d>` or
:ref:`follow the roadside warning in Qtenv <salzburg-qtenv>`.

This case study extends the course from a following car’s brake warning
to a different conflict at a crossing. A rider and a car approach a
shared area. The experiment asks what communication and an onboard
response could change in a replay of measured movements. The radio,
detector and braking choices are experimental assumptions described below.

What happened on the road?
--------------------------

A roadside laser scanner tracked the pair at Sterneckstraße and Linzer
Bundesstraße in Salzburg, Austria. The excerpt starts at 16:48:02.989
local time on 1 June 2025. The signal records assign both movements to
group ``30:63:1``, which stayed green throughout these seven seconds.

The rider approached at 25.1 km/h, faster than the car at 17.0 km/h.
Both slowed, but the rider's speed fell to 8.5 km/h. Read down from the
speed curves to the two bars. They show when each road user occupied the
part of the road that both passed through.

.. figure:: media/salzburg-recording.svg
   :width: 100%
   :alt: The rider slows from 25.1 to 8.5 km/h. The car occupies the shared area from 3.099 to 4.899 seconds and the rider from 5.298 to 6.098 seconds.

   The car left at 4.899 s. The rider entered at 5.298 s. Their
   **post-encroachment time** was 5.298 − 4.899 = 0.399 s.

The scanner samples at about 10 times per second. It therefore places
the gap between the car leaving the area and the rider entering it at
roughly four tenths of a second. That measurement does not establish
when the driver saw the rider or how much warning time was available.

.. _salzburg-player:

What if the rider kept going?
-----------------------------

Choose **Recorded encounter** and press **Replay** to follow the measured
tracks. Then switch to **No warning**. The simulated runs use the same
two paths, initial speeds and vehicle dimensions. Without a stop command
the car holds 4.73 m/s and the rider holds 6.98 m/s.

.. raw:: html
   :file: replay.html

:download:`Download the interactive replay <replay.html>` to open it
offline in a browser. The player interpolates positions between samples.
The recorded clock starts at the first observation. In the live views
the clock shows simulation time, with the first observation at 0.050 s.

Press **Rider clears** and switch among **No warning**, **Rider VAM ·
100 ms** and **Roadside · CAN and FlexRay**. Watch the front of the blue
car relative to the dashed circle.

Use 2.95 s as a common comparison point. It is the first traffic
sample at which the rider’s rear has passed the crossing point. The
unwarned car is already 0.34 m past it. The car using rider reports
stops **6.51 m short**, while the roadside warning case stops
**6.75 m short**.

The simulation comparison measures lane distance to a **point**. The
recorded post-encroachment time measures the interval between visits to
an **area**. The point comparison helps isolate the command’s effect.
It does not establish whether a crash would have occurred on the road.

.. _salzburg-d2d:

Can the rider reach the car directly?
--------------------------------------

Yes. In ``D2D`` the rider broadcasts a **Vulnerable Road User Awareness
Message (VAM)** every 100 ms over ITS-G5. The car hears the rider
directly, without a roadside station or cellular network. The VAM
describes where the rider is and how fast they are moving. The car
decides whether to brake.

.. figure:: media/salzburg-rider.mp4
   :class: controls no-scaled-link
   :width: 100%
   :alt: At 100 ms intervals the eighth rider report triggers braking. At 500 ms intervals the third report triggers braking 300 ms later.

   **Watch the orange link.** Both riders send their first report at
   0.250 s. The film stretches the two transmissions that trigger
   braking, keeping the simulation clocks synchronized.

The car knows its own speed and distance along the turning lane to the
marked crossing. Its information about the rider comes from the report.
It projects the reported position along the reported heading, accounting
for the age of the position fix. If the projected line misses the
crossing by more than 2 m, the application ignores the report. Otherwise
it compares the predicted arrival times of the two front ends.

At 0.850 s the predicted time for the car to reach the crossing is still
2.03 s. The next report arrives at
0.950200 s. The car now predicts **1.93 s for itself and 1.67 s for
the rider**. Both are within two seconds and the gap is less than
half a second. The car immediately requests braking over the Controller
Area Network (CAN). The gateway forwards the command at 0.950418 s.
The FlexRay actuator requests a stop at 0.952146 s.

.. figure:: media/salzburg-vam.svg
   :width: 100%
   :alt: Relative to the roadside alarm at 0.90 s, the next VAM waits are 50, 150 and 350 ms. The car stops 6.51, 6.04 and 5.09 metres short.

   Each filled dot is the rider report that triggered braking. The
   blue line marks the alarm time in a separate roadside run.

In ``D2D500`` the rider sends at 0.750 s and then at 1.250 s. The
extra 0.300 s compared with ``D2D`` lets the car travel another
4.73 × 0.300 = **1.42 m**. The radio delivery itself takes about
0.0002 s in both cases. The difference depends on when the first
report was sent as well as the interval. Try ``D2D200`` for a third
schedule.

Which message triggers the brakes?
----------------------------------

Run ``D2D`` and ``Cooperative`` in Qtenv until **0.96 s**. The orange
oval marks the equipped rider. The ``detector`` icon remains in both
views because it records distances for comparison. In ``D2D`` it
performs no roadside risk calculation.

.. container:: sz-pair

   .. figure:: media/qtenv-d2d.png
      :width: 100%
      :alt: The D2D canvas shows eight rider reports received by the turning car with no roadside station.

      **Rider only.** Eight reports reached the car. The last one
      triggered its local decision.

   .. figure:: media/qtenv-cooperative.png
      :width: 100%
      :alt: Qtenv shows eight VAM deliveries and one roadside transmission received by both road users.

      **Both paths.** The roadside unit issued one warning. Both the
      rider and the car received it, so the green panel counts two
      deliveries.

The roadside warning reaches the car at 0.900248 s. Its own prediction
confirms the risk about 50 ms later. The first accepted trigger wins
for this encounter, so only **one CAN command** goes to the gateway.
In ``Fallback`` the roadside unit transmits on another channel.
The car still acts on the eighth VAM, reproducing the rider-only
speed and distance samples.

Two other configurations leave the car’s motion unchanged for different
reasons. Compare the replay’s VAM counters, then check whether the
application considers the received information fresh enough to use.

* In ``D2DLoss`` the rider sends 69 reports on a different channel.
  The car receives none.
* In ``D2DStale`` all 69 arrive, but the rider's clock is 300 ms
  behind. Every report looks older than the car's 250 ms limit.
  Neither case produces a brake request.

In ``D2DBusy`` eight extra stations send Cooperative Awareness Messages
(CAMs) in a burst around 0.950 s. The eighth VAM arrives after 350 µs
instead of 200 µs. The command still catches the same FlexRay slot,
so the actuator time is unchanged. This deliberately timed burst
illustrates one contention event. It gives no estimate of typical
traffic load in Salzburg.

Inspect a rider report
----------------------

Open the :download:`rider capture <media/salzburg-rider.pcapng>` in
Wireshark. Select frame 8 and expand BTP-B port 2018 and the ITS
payload. The 34-byte VAM identifies station 20 as a cyclist. Its speed
value of 698 means 6.98 m/s and its heading value of 1043 means 104.3°
clockwise from north. Frame 1 also carries the rider profile and takes
35 bytes. In this run the profile returns every two seconds.

.. code-block:: bash

   rodas --release -u Cmdenv -c D2D -r 0 --result-dir=results \
     '--*.connectedRider.captureEnabled=true' \
     '--*.connectedRider.wlan.mac.fcsMode="computed"' \
     '--*.connectedRider.pcapRecorder.pcapFile="${resultdir}/rider.pcapng"'

The VAM uses the ASN.1 schema and unaligned Packed Encoding Rules in
`ETSI TS 103 300-3 V2.4.1 <https://www.etsi.org/deliver/etsi_ts/103300_103399/10330003/02.04.01_60/ts_10330003v020401p.pdf>`_,
clause 7.4 and Annex A. The simulation sends unsigned individual reports
on a fixed schedule. The codec also handles cluster and motion prediction
containers. This experiment omits cluster management, adaptive generation
and the signing required for deployment.

How does the roadside unit decide?
----------------------------------

At each 50 ms traffic step the detector divides the remaining distance
along each path by the road user's current speed. It considers the two
front ends while both are moving towards the crossing. At 0.900 s the
calculation gives

.. list-table::
   :header-rows: 1

   * - Approach
     - Distance
     - Speed
     - Time to crossing
   * - Turning car
     - 9.35 m
     - 4.73 m/s
     - 1.98 s
   * - Through rider
     - 12.12 m
     - 6.98 m/s
     - 1.74 s

Divide each distance by its speed to reproduce the estimates. Both are
inside the chosen two-second horizon, and their difference of about
0.24 s is inside the chosen 0.5 s tolerance. One step earlier the car
was still just beyond the horizon. At 0.900 s the detector therefore
raises one alarm for the pair.

The roadside unit broadcasts a Decentralized Environmental Notification
Message (DENM) over ITS-G5. It identifies a crossing collision risk
(cause 97, subcause 2), covers a 40 m radius around the crossing and
remains valid for three seconds.

Where does the warning spend its time?
--------------------------------------

Inside a vehicle, electronic control units exchange commands over
onboard networks. CAN is a shared vehicle bus and FlexRay provides
scheduled transmission slots in this model. A gateway transfers the
command between them. The brake actuator is the component that accepts
the command and requests a traffic response.

Once the car accepts the DENM, it sends an eight-byte brake command over
CAN. The gateway hands the command to the FlexRay controller. Watch the
clock between that handoff and the start of transmission in slot 3. That
wait takes longer than the radio and CAN deliveries combined.

.. figure:: media/salzburg-warning.mp4
   :class: controls no-scaled-link
   :width: 100%
   :alt: The DENM reaches the car, the CAN command reaches the gateway and the FlexRay controller waits for slot 3. The actuator requests a stop at 0.902146 seconds.

   **Follow the packet and the command.** The large clock shows
   simulation time. The list starts at detection. Playback stretches
   each stage separately. Use the diagram below to compare durations.

.. figure:: media/salzburg-warning.svg
   :width: 100%
   :alt: Of the 2.146 milliseconds from detection to a stop request, 1.649 milliseconds elapse between forwarding to the FlexRay controller and transmission.

   The upper labels mark elapsed milliseconds. The lower labels show
   the duration of each stage in microseconds. The wait for slot 3
   accounts for about **77%** of the time to the stop request in this run.

The radio takes 248 µs from submission to acceptance. A further 218 µs
elapse before the gateway accepts the CAN payload and passes it to the
FlexRay controller. The gateway's ``gatewayForwarded`` signal
marks that handoff. The controller starts transmitting in slot 3 on
channel A at 2.115 ms after detection. At the end of the slot the
receiving controller delivers the payload to the brake actuator. The
actuator requests zero speed for three seconds.

Why do the direct and onboard responses tie?
--------------------------------------------

The direct response requests a stop at 0.900248 s, and the onboard
response requests one at 0.902146 s. Both requests reach the SUMO
manager before 0.950 s.
At that step the manager reads the latest positions and speeds, then
submits the waiting requests. The first lower speed appears in the
**following** sample at 1.000 s.

.. figure:: media/salzburg-steps.svg
   :width: 100%
   :alt: Direct and Onboard reach the 0.95 second step and show a lower speed at 1 second. Delayed reaches the 1.05 second step and shows a lower speed at 1.10 seconds.

   Follow each row from the request (circle) to the next traffic step
   (square) and the first lower speed (diamond). The vertical lines
   are 50 ms apart. All three rows use run 0.

.. admonition:: Exercise · Compare request times with traffic steps

   The direct request arrives at 0.900248 s and the onboard request at
   0.902146 s. Must the first produce an earlier lower-speed sample?

   No. Both reach the manager before the 0.950 s traffic step, and both
   first show lower speed at **1.000 s**. The tie depends on their
   position relative to the step boundary.

In ``Delayed`` the gateway holds the command for another 100 ms. That
moves the first lower speed to 1.100 s. At 4.73 m/s the car travels an
extra **47 cm** before slowing. The result depends on the initial speed,
the slot schedule and the traffic step.

.. _salzburg-qtenv:

Trace the warning in Qtenv
--------------------------

Build RODAS in release mode with the :doc:`extended framework </README>`.
From the RODAS root, start the :download:`network <../Salzburg.ned>`
with the same run used in the figures.

.. code-block:: bash

   source setenv
   cd showcases/wireless/itsg5/salzburg
   rodas --release -u Qtenv -c Onboard -r 0

Find ``roadside``, ``car`` and the DENM panel in the lower left of the
:download:`Qtenv overview <media/qtenv-salzburg.png>`. Choose **Run Until**
and **Express** mode. Enter **0.90010 s** and then **0.90030 s** as
absolute times in the same run. Qtenv may show the last event just before
the requested time. The traffic stays still between these pauses.

.. container:: sz-pair

   .. figure:: media/qtenv-issued.png
      :width: 100%
      :alt: The roadside unit has issued one DENM and the car has received none.

      **0.90010 s.** The ring marks submission. The panel still says
      *Awaiting reception*.

   .. figure:: media/qtenv-received.png
      :width: 100%
      :alt: An arrow from the roadside unit to the car shows a DENM delay of 0.248 milliseconds.

      **0.90030 s.** The arrow ends at the car. The panel reports one
      reception and a delay of 0.248 ms.

Can the radio succeed while the car keeps moving?
-------------------------------------------------

Run ``Outage`` instead of ``Onboard``. Pause at **0.90030 s** and
double-click ``onboard``. The radio has delivered the warning. Look at
``bus`` between ``source`` and ``gateway``.

.. figure:: media/qtenv-gateway.png
   :width: 100%
   :alt: Qtenv shows DATA above the CAN bus. A gateway connects it to FlexRay taps leading to two peers and to a separate Ethernet receiver.

   **Inside the car during the outage.** The CAN bus shows ``DATA``.
   Follow the upper branch from ``gateway`` through the FlexRay taps to
   ``peer[1]``, which contains the brake actuator. The separate
   ``receiver`` on the lower branch is an Ethernet endpoint.

The gateway is unavailable from 0.850 s until 0.950 s. The CAN command
arrives at 0.900466 s, during that interval, and the gateway drops it.
The radio delivery counter alone cannot expose this onboard failure. Return to the top
level and continue to **2.96 s** to see the traffic sample at 2.95 s.
Qtenv places each icon at the front of the vehicle. The icon size is
independent of the vehicle's length. What would you conclude from the
DENM panel alone?

.. container:: sz-pair

   .. figure:: media/qtenv-onboard.png
      :width: 100%
      :alt: Onboard has one DENM reception and the car is stopped before the crossing.

      **Onboard.** The actuator requested a stop. The car is waiting
      before the marked point.

   .. figure:: media/qtenv-outage.png
      :width: 100%
      :alt: Outage has the same DENM delay and count but the car has reached the crossing.

      **Outage.** The counter and delay are identical. The command
      never reached the actuator.

Now try ``RadioLoss``. The roadside unit sends on channel 4 while the
car listens on channel 2. At 2.96 s the car is in the same position as
in ``Outage``, but the :download:`radio-loss capture <media/qtenv-radio-loss.png>`
shows **zero receptions**. Use the last stage reached to distinguish
a missing radio delivery from a failed gateway.

Compare the roadside runs
-------------------------

``Recorded`` replays 69 synchronized observations per road user at
their original intervals. For the six roadside configurations, compare
the car's front at the same 2.95 s sample in every run.

.. list-table::
   :header-rows: 1
   :widths: 23 48 29

   * - Configuration
     - Last action before the comparison
     - Car at 2.95 s
   * - ``Unwarned``
     - Detector raises a silent alarm
     - 0.34 m past
   * - ``Direct``
     - Radio application requests a stop
     - Stopped 6.75 m short
   * - ``Onboard``
     - FlexRay actuator requests a stop
     - Stopped 6.75 m short
   * - ``Delayed``
     - Actuator requests a stop 100 ms later
     - Stopped 6.28 m short
   * - ``RadioLoss``
     - Roadside unit sends the warning
     - 0.34 m past
   * - ``Outage``
     - Gateway drops the CAN command
     - 0.34 m past

From the same directory, run the :download:`comparison <../check.py>`
or keep the results of a single run to inspect in the IDE.

.. code-block:: bash

   python3 check.py
   rodas --release -u Cmdenv -c Onboard -r 0

The comparison uses fresh temporary results for all 15 configurations
and three controls. Narrowing the arrival tolerance to 0.1 s suppresses
the alarm in separate roadside and rider runs. Disabling
``acceptCrossingRisk`` in ``Onboard`` leaves radio delivery intact
and suppresses the CAN request. Use ``python3 check.py --update`` to
refresh the embedded traces after a successful comparison.

Inspect the warning in Wireshark
--------------------------------

Open the :download:`roadside capture <media/salzburg-roadside.pcapng>`
in Wireshark or capture the frames from a fresh run.

.. code-block:: bash

   rodas --release -u Cmdenv -c Onboard -r 0 --result-dir=results \
     '--*.roadside.captureEnabled=true' \
     '--*.roadside.wlan.mac.fcsMode="computed"' \
     '--*.roadside.pcapRecorder.pcapFile="${resultdir}/rsu.pcapng"'

The first frame is a beacon. Use seconds since the Unix epoch to read
the simulation clock. Frame 2 has timestamp 0.900248 s, 0.488494 s after
the beacon. In the DENM, find ``crossingCollisionRisk`` under
``collisionRisk97``. The event position at 47.8096357° N, 13.0640181° E
marks the crossing. The sender's coordinates differ because the unit
stands beside the road. The capture verifies the transmitted contents.
Check reception separately at the car.

Let the car assess a roadside observation
-----------------------------------------

Run this additional comparison from the same directory.

.. code-block:: bash

   rodas --release -u Cmdenv -c CpmCapture -r 0 --result-dir=results --sim-time-limit=3.2s

Open ``results/roadside.pcap`` and look for BTP-B port 2009. The roadside
unit sends Collective Perception Messages (CPMs). The first report
describes a fixed sensor and two objects. Later reports can list one
object even while the unit tracks two. The car uses the rider's reported
centre, length, orientation and velocity to estimate when the rider's
front will reach the crossing. The rider carries no radio.

A collective perception message carries observations of objects that
the sender has sensed. It can describe a rider with no radio, but the
receiver depends on the sender’s sensor coverage and on successful
message delivery. The two controls isolate those dependencies.

The report at 1.1 s triggers braking at about 1.102 s. At 2.95 s the
front of the car is still 5.80 m upstream. Compare ``CpmLoss``, where
the receiver listens on a different channel, with ``CpmBlocked``, where
the roadside sensor cannot see the rider. Neither produces a brake
command. In the second case the car still receives reports. Both the
blind spot and the sensor coverage are assumptions of this experiment.

What comes from Salzburg?
-------------------------

The excerpt, diagrams and videos adapt event 3236809, scenario 3B, from
M. Steinmaßl, K. Rehrl and T. Vornberger,
`SIT-PET v1.1 <https://doi.org/10.5281/zenodo.19231310>`_,
under `CC BY 4.0 <https://creativecommons.org/licenses/by/4.0/>`_.
Their `data paper <https://doi.org/10.3390/data11040068>`_ explains how
they measured the tracks and calculated the shared area.

The :download:`importer <../import_event.py>` converts the measured
positions to local metres around the published crossing and extends
the paths beyond the last observation for SUMO. The
:download:`excerpt <../event.json>` retains the event and green interval.
All inputs are included. To rebuild them with Python 3.11 or later,
download `examples.zip <https://zenodo.org/records/19231310/files/examples.zip?download=1>`_
and run ``python3 import_event.py /path/to/examples.zip``.

The drawing is schematic. The SUMO paths cross without a shared
junction, so the traffic simulator imposes no automatic yielding. A
bicycle stands in for the recorded two-wheeler. Driver decisions, rider
reactions and collision response are outside this model. The roadside
detector reads both SUMO lane observations without sensing delay. The rider and roadside
radios, detection thresholds, braking response and faults are experimental
choices in :download:`omnetpp.ini <../omnetpp.ini>`.

The figures use release run 0 with OMNeT++ seed 0, embedded SUMO seed 42
and a 7.051 s time limit. The :download:`media notes <media/README.md>`
give the capture times, event-log interval and commands for the
:download:`plotting script <plot.py>`.

The :doc:`motorway study <../../highway/doc/index>` combines these ideas
on a longer road. It follows a geographic warning through moving traffic
and compares message acceptance with the requested speed response.
