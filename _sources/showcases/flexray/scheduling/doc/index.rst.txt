Static Slots and Independent Dynamic Channels
=============================================

ECU 1 sends the same data in slot 87 on two channels. Will the two
transmissions start together? First leave slot 86 empty. Then fill it
on A alone and predict which copy of slot 87 moves.

Use the :doc:`stock INET release build </README>` and the
:doc:`FlexRay lab setup </showcases/flexray/index>`. The timing analysis
uses recorded events. You can run it without Qtenv or live traffic.

Slot 3 belongs to the **static segment**. Its start time is fixed
within each cycle. Slots 86 and 87 belong to the **dynamic segment**.
On each channel, ``FlexRayController`` spends one short interval,
a **minislot**, on an empty dynamic slot. A transmission takes several
minislots. The two channels can therefore reach slot 87 at different
times even when their cycles start together.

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

Use ECU 0's start of cycle 8 as time zero for every row. The first
time in a row comes from the transmitting ``FlexRayPhy`` at ECU 1.
The second comes from the receiving ``FlexRayDemoApp`` at ECU 2.
Compare starts with starts and deliveries with deliveries.

With slot 86 empty, both copies start at 2,988.142 µs. A two-byte
frame in slot 86 on A moves the A start to 3,015.139 µs. The B start
stays put. As a second check, static slot 3 starts 74.007401 µs after
the cycle begins in both runs.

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
   3,020.120405 from 3,047.120405 µs. Occupying slot 86 takes four
   minislots instead of one. The extra three cost about 3 × 9 = 27 µs.

   Why is the shift at the transmitter 26.997300 µs? ECU 1's clock
   runs 100 parts per million fast in this configuration. Its nominal
   27 µs take about 27 / 1.0001 µs of simulation time. ECU 2 uses
   its own clock to deliver the frame at a slot boundary.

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
