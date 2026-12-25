CAN Bus Showcases
=================

A Controller Area Network (CAN) lets several electronic control units
(ECUs) share one bus. A frame's identifier says what it carries and helps
decide who goes first. Start with **arbitration** to see how four senders
take turns. Then try **background traffic** to see why even the winner can
be late.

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
