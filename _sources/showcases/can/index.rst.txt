CAN Bus Showcases
=================

Four electronic control units (ECUs) start sending at once. The brake
controller wins every contest it enters. In a separate run, a command
with the same priority arrives more than a millisecond late.

Start with **arbitration** to see how the frame identifier decides who
goes first on a shared Controller Area Network (CAN). Then try
**background traffic** to see what happens when the command arrives
after another frame has started.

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
