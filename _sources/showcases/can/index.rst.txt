CAN Bus Showcases
=================

Controller Area Network connects vehicle controllers on a shared bus. A
controller is a computer responsible for a function such as braking or
engine management. These labs trace what happens between an application
preparing a frame and another application receiving it.

Imagine a following car preparing a brake command while other controllers
share its bus. The chapters begin with arbitration between simultaneous
frames and error handling. They then send a diagnostic record in pieces,
measure its effect on a command, select frames at a receiver, examine
bit-level timing and compare sensor polling with periodic updates.

.. figure:: can-path.svg
   :alt: Each sender queues a frame. The bus selects one bid. A receiving controller checks the frame before deciding whether to give it to the application.

   Count at three points. A frame can wait through several rounds, appear
   once on the wire and reach only some applications.

.. toctree::
   :maxdepth: 1

   arbitration/doc/index
   errorconfinement/doc/index
   isotp/doc/index
   coexistence/doc/index
   filtering/doc/index
   bitstuffing/doc/index
   rtroneshot/doc/index

Reading the results
-------------------

Follow a frame through the points in the diagram. A lost arbitration bid
counts a contest for the bus. A capture records a completed frame at one
interface. An application counter records a later delivery decision. The
chapters use these distinct observations to explain waiting, filtering
and incomplete transfers.

After :doc:`building RODAS </README>`, start each command block at the
repository root. These examples use run 0, seed set 0 and the release build.
Use Qtenv to step through individual events. The plotting scripts use
NumPy, Matplotlib and the OMNeT++ Python environment. TShark is optional
for inspecting packet captures.

* The scalar file (``.sca``) gives totals such as frames received. The
  vector file (``.vec``) shows when values changed.
* A packet capture (``.pcap``) records frames at a particular interface.
  A receive timestamp marks completion there. A capture can include
  frames that the controller later filters out.
* In the topology diagrams, open a ``CanNode`` and follow ``app[0]`` to
  ``can[0]``. Its queue holds waiting frames, ``CanMac`` controls access
  and ``CanPhy`` calculates timing. The shared ``CanBus`` compares the
  competing transmissions.

See :doc:`/users-guide/ch-can` for frame formats, priority and error handling.

Begin with :doc:`arbitration/doc/index` and follow the lessons in the order
above. Each builds on a different observation point along the frame's path.
