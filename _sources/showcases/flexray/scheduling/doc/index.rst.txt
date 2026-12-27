Static Slots and Independent Dynamic Channels
=============================================

Once controllers share a cycle, when does a value get its turn? A static
slot has a fixed place in the cycle. A dynamic segment provides additional
opportunities whose timing depends on earlier activity.

Use the :doc:`stock INET release build </README>` and the
:doc:`FlexRay lab setup </showcases/flexray/index>`. The timing analysis
uses recorded events. You can run it without Qtenv or live traffic.

In that segment, ``FlexRayController`` advances past an empty slot in one
short interval called a **minislot**. An occupied slot takes longer. This
lab sends a copy of slot 87 on each of two channels and fills the preceding
slot on A in one run. Compare the resulting times to see how each channel
advances.

Setup
-----

Channel A is a passive bus and channel B uses an active star. Both
configurations wake B then A and coldstart the same three controllers.
ECU 0 writes the static slot 3 buffer on A. ECU 1 writes dynamic slot 87 on
both channels. The schedule provides a slot 86 buffer on A for ECU 0 in
every eighth cycle. ``EarlierSlotEmpty`` leaves that buffer empty.
``EarlierSlotOccupied`` enables the periodic writes to that buffer.

.. figure:: ../../wakeup/doc/figures/mixed-channels.png
   :align: center
   :alt: Qtenv canvas showing the blue A bus and the green B star carrying separate copies of the schedule.

   The mixed topology gives each ECU two independent channels. ECU 0 sends
   slot 86 over the blue bus. ECU 1 sends slot 87 over both paths.

Results
-------

Read across the table to follow a frame from ``FlexRayPhy`` at ECU 1
to ``FlexRayDemoApp`` at ECU 2. The start and delivery columns observe
different ends of the path, so their difference includes transmission and
reception. Compare the two B rows as a control for the change made on A.

Both copies of slot 87 start together when slot 86 is empty on A and B.
When A carries slot 86, the earlier transmission occupies multiple
minislots. The A copy of slot 87 starts about 27 µs later and reaches ECU 2
about 27 µs later. The start and delivery on B are identical across the two
runs. Slot 3 starts at 74.007401 µs after ECU 0's cycle start in both runs.

.. figure:: media/scheduling.png
   :align: center
   :alt: A two-panel timing plot showing static slot 3 at the same time in both runs and dynamic slot 87 shifting later only on A.

   The left panel shows static slot 3. In the dynamic window on the right,
   the orange square marks the earlier slot 86 transmission. The blue slot
   87 start and arrival move later on A, while the two green B rows align.

.. list-table:: Events in cycle 8 relative to ECU 0's cycle start (µs)
   :header-rows: 1

   * - Configuration
     - Channel
     - Slot 87 starts
     - Slot 87 delivered to ECU 2
   * - ``EarlierSlotEmpty``
     - A
     - 2988.141995
     - 3020.120405
   * - ``EarlierSlotEmpty``
     - B
     - 2988.141995
     - 3020.120405
   * - ``EarlierSlotOccupied``
     - A
     - 3015.139295
     - 3047.120405
   * - ``EarlierSlotOccupied``
     - B
     - 2988.141995
     - 3020.120405

.. admonition:: Exercise · Calculate the shift

   How much later does slot 87 reach ECU 2 on A when slot 86 is occupied?
   Does the B copy shift too?

   **A is 27 µs later and B does not shift in these runs.** Subtract
   3020.120405 from 3047.120405 µs. The A transmission consumes extra
   minislots, while the independent B timeline is unchanged.

Plot the static and dynamic windows with ``python3 ../analyze.py scheduling``.
The script selects the cycle from ECU 0's ``cycleStarted`` vector. It uses
``frameTransmissionStarted`` on the transmitting PHYs and ``receivedOnA``
and ``receivedOnB`` on ECU 2's host, with frame IDs as the vector values.

Run the configurations
----------------------

Run from ``showcases/flexray/scheduling``.

.. code-block:: sh

   rodas --release -u Cmdenv -c EarlierSlotEmpty -r 0
   rodas --release -u Cmdenv -c EarlierSlotOccupied -r 0

:download:`Simulation configuration <../omnetpp.ini>`.

Continue to :doc:`../../dependability/doc/index` to test what happens
when a channel or both paths become unavailable.
