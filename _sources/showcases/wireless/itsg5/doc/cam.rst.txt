Cooperative awareness messages
==============================

Over four seconds the listener receives three position reports from a
parked car and ten from a car travelling toward it at 15 m/s. Work from
the motion trigger to the receiver to explain the difference. Compare
the generation count at ``CamService``, the transmitting interface
capture and the listener’s receive count.

To reproduce the radio timings, use the :doc:`extended INET release build
</COMPATIBILITY>` and the :doc:`ITS-G5 lab setup <index>`. This network
runs in Cmdenv without a live SUMO road.

A following car needs an estimate of the motion of the vehicle ahead. A
Cooperative Awareness Message (CAM) is a periodic or motion-triggered
status report that can contribute to that estimate. Its heading describes
the direction of travel. These reports do not themselves command a brake.

Each CAM carries position, heading and speed. Only ``vehicle`` originates
CAMs here. It starts at x = 120 m, and the listening ``receiver`` stays
at x = 180 m. The nearby ``relay`` can hear the sender while in range.
``GeoNetworking`` sends each CAM one hop, so the relay does not
retransmit it. At a listener, ``Btp`` delivers the report to
``CamService`` on port 2001.

.. figure:: figures/road-topology.png
   :align: center
   :alt: Qtenv canvas showing the roadside station, relay, sending vehicle, and receiver from left to right.

   The road topology in Qtenv at startup. In ``CamMoving``, the red car
   moves toward the receiver on the right.

.. code-block:: sh

   for config in CamStationary CamMoving; do
       rodas --release -u Cmdenv -c "$config" -r 0
       tshark -n -r "results/$config-cam.pcapng" -Y 'btpb.dstport == 2001' \
           -T fields -e frame.time_epoch -e its.stationId -e its.speedValue
   done

Both runs last four seconds with seed set 0. The capture records transmitted
MAC frames. Its timestamps are simulation seconds and the decoded speed
field is in cm/s.

.. figure:: media/cam-transmissions.png
   :align: center
   :alt: Timeline with three evenly spaced CAMs from the parked vehicle and ten more closely spaced CAMs from the moving vehicle.

   Each mark is one CAM in the transmitting vehicle's MAC capture.

Compare the two rows at the same time origin. Both cars send their
first CAM at about 1.055 s. After that, the car checks its movement
every 100 ms and can generate a report when it crosses the configured
distance threshold.

.. list-table::
   :header-rows: 1

   * - Configuration
     - Vehicle CAMs generated
     - CAMs decoded by the receiver
     - Spacing between transmissions
   * - ``CamStationary``
     - 3
     - 3
     - About 1 s
   * - ``CamMoving``
     - 10
     - 10
     - About 300 ms

.. admonition:: Exercise · Predict the next motion trigger

   At 15 m/s the car moves 4.5 m in three checks and crosses the
   4 m threshold. If it traveled at 9 m/s on the same straight road,
   would the fourth check be enough to trigger a report by distance?

   **Count the checks.** At the fourth check it would have moved
   3.6 m. The fifth check, at 500 ms, would be the first
   to exceed 4 m. This prediction considers only the distance rule.
   A change in heading or speed can trigger a report sooner.

The sender capture establishes that a frame was transmitted. To see
whether a listener decoded it, compare ``camGenerated``,
``camTransmitted`` and ``camReceived`` below. The roadside station is
beyond the originating vehicle’s range in these runs and decodes zero CAMs.

.. code-block:: sh

   opp_scavetool query -l -T s \
       -f 'module =~ "**.cam" AND name =~ "cam*:count"' \
       results/CamStationary-*.sca results/CamMoving-*.sca

Why does Cmdenv report an unused speed?
---------------------------------------

The common settings in ``omnetpp.ini`` specify 2 m/s. The stationary
configuration selects ``StationaryMobility``, which has no speed
parameter. Cmdenv therefore reports unused speed and heading settings.
The moving configuration selects ``LinearMobility`` and sets its own
speed. Query recorded parameters to identify the values actually used.

.. code-block:: sh

   opp_scavetool query -l -T p \
       -f 'module =~ "**.vehicle.mobility" AND (name =~ "typename" OR name =~ "initialX" OR name =~ "speed")' \
       results/CamStationary-*.sca results/CamMoving-*.sca

Both runs start at ``120m``. Only the moving car has a ``speed`` row.
Its value, ``15mps``, explains why the car crosses the 4 m threshold
in three checks. Next, :doc:`denm` follows a different message that
describes a road hazard and can be forwarded toward a geographic area.
