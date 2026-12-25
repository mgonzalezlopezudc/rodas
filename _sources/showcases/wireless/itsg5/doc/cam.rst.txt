Cooperative awareness messages
==============================

What triggers a new position report? Watch ``CamService`` sample the
vehicle's motion, then compare its generation count with the transmitting
interface's capture and the listener's receive count.

A vehicle sends Cooperative Awareness Messages (CAMs) to advertise its
position, heading, and speed. Compare a parked vehicle with the same
vehicle approaching a listener at 15 m/s. Only ``vehicle`` originates
CAMs in these runs. It starts at x = 120 m and the listening ``receiver``
stays at x = 180 m. The nearby ``relay`` can also hear the sender while
within range. ``GeoNetworking`` sends each CAM just one hop.
``Btp`` uses destination port 2001 to hand it to the receiving ``CamService``.
The station called ``relay`` does not retransmit CAMs.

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

In both runs the first CAM goes out at about 1.055 s. The moving
vehicle travels 1.5 m per 100 ms check. After two checks it has
moved only 3 m. At the third it has moved 4.5 m, which exceeds the
4 m trigger. This explains the 300 ms spacing in the moving run.

A sender capture alone cannot tell you whether the listener decoded
the packet. Compare ``camGenerated``, ``camTransmitted`` and
``camReceived`` below. The roadside station, beyond the range of the
originating vehicle in these runs, decodes zero CAMs.

.. code-block:: sh

   opp_scavetool query -l -T s \
       -f 'module =~ "**.cam" AND name =~ "cam*:count"' \
       results/CamStationary-*.sca results/CamMoving-*.sca

Why does Cmdenv report an unused speed?
---------------------------------------

The common settings in ``omnetpp.ini`` specify 2 m/s.
``CamStationary`` selects ``StationaryMobility``, which has no speed
parameter, so Cmdenv reports that the speed and heading settings had
no effect. ``CamMoving`` selects ``LinearMobility`` and sets its own
speed. Query the parameters recorded in each run to see which values
the model actually used.

.. code-block:: sh

   opp_scavetool query -l -T p \
       -f 'module =~ "**.vehicle.mobility" AND (name =~ "typename" OR name =~ "initialX" OR name =~ "speed")' \
       results/CamStationary-*.sca results/CamMoving-*.sca

Both runs start at ``120m``. Only the moving car has a ``speed`` row.
Its value, ``15mps``, explains why the car crosses the 4 m threshold
in three checks.
