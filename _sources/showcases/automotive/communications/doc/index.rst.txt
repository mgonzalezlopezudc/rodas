Five communication experiments
==============================

In the braking study you could follow a single command from a
warning to a change in speed. Now imagine someone hands you just
a capture file. How much of that story can you reconstruct?

Start at a crossing where a roadside sensor reports a cyclist. Move
on to two ambulances competing for a green light. In both cases,
look for the moment when a vehicle or controller acts on a message.
Then bring the recorder inside the car. A wheel sensor sends 13
samples and all 13 arrive, yet every command can miss its deadline.
A maintenance tool gets an acknowledgement and can still wait in
vain for the vehicle identifier.

You can work through the packet captures in Wireshark without
building RODAS. For each experiment, write down the last fact you
can establish from the capture alone. The logs and plots let you
check what happened beyond that observation point.

.. toctree::
   :maxdepth: 1

   crossing
   priority
   ethernet
   diagnostics
   timing

Running the comparisons
-----------------------

The first two experiments share the crossing chapter. Phase 1
uses a roadside sensor and phase 2 follows a protected command.
Phase 3 covers signal priority, phase 4 Ethernet scheduling and
phase 5 diagnostics. The final chapter combines two further timing
experiments with a separate command.

After :doc:`building RODAS </README>` in release mode, run from
the project root. Stock INET supports phases 4 and 5. Use
:doc:`extended INET </COMPATIBILITY>` for all five. For example,
to repeat the diagnostic read, run

.. code-block:: bash

   source setenv
   python3 examples/automotive/check_communications.py --phase 5

Omit ``--phase 5`` for the complete comparison. The first output line
gives the result directory. Each subdirectory holds one configuration
and run number. Look in ``run.log`` for packet contents, ``.sca`` for
totals and ``.vec`` for individual event times.

These are single-run observations with OMNeT++ 6.5.0, SUMO 1.25.0,
OMNeT++ seed set 0 and SUMO seed 42. The
`experiment guide <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/communications.md>`__
lists the controls, configuration files, standards editions and scope of
the comparisons. For captures, read the frame timestamps as seconds
since the simulation began. Wireshark's default relative time starts at
the first recorded frame.

Open :doc:`the crossing study <crossing>` and locate the first report
that could lead the car to brake.
