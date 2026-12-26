Five communication experiments
==============================

A diagnostic tester gets a positive acknowledgement in two runs. Only
one returns the vehicle identifier. A wheel sensor sends 13 samples
in three runs. All 13 reach the actuator every time, yet one schedule
misses every deadline.

Follow a packet to the point where a decision is made. Each experiment
pairs a successful delivery with a change that can prevent the intended
outcome. You can inspect the captures in Wireshark without building RODAS.

.. toctree::
   :maxdepth: 1

   crossing
   priority
   ethernet
   diagnostics
   timing

Running the comparisons
-----------------------

After :doc:`building RODAS </README>` in release mode, run from the project
root. Stock INET supports phases 4 and 5. Use :doc:`extended INET
</COMPATIBILITY>` for all five.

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
