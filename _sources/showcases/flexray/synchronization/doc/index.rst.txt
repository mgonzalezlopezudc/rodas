Keeping FlexRay Cycles Aligned
==============================

Startup gives the controllers a common cycle. Each still schedules its
slots using its own oscillator, whose rate can differ slightly from its
peers. That difference accumulates, so the cluster needs continuing timing
corrections.

Use the :doc:`stock INET release build </README>` and the
:doc:`FlexRay lab setup </showcases/flexray/index>`. The timing analysis
uses recorded events. You can run it without Qtenv or live traffic.

This lab compares cycle starts across three ECUs, then changes one
oscillator during a run. It shows what synchronization accomplishes and
how the controllers respond when their timing source changes.

Setup
-----

Each ``FlexRayNode`` has a local clock. ``FlexRayController`` compares
expected and measured frame arrival times and adjusts its schedule. A clock
running 100 parts per million (ppm) fast gains 100 µs per second if left
uncorrected. A slow clock moves the same boundaries in the opposite
direction.

The first two configurations use the same passive bus and schedule for
240 ms. In ``NominalClocks`` all three oscillators run at their nominal
rate. In ``OscillatorDrift`` their offsets are −100, +100 and 0 ppm.
Without correction the fastest and slowest clocks would drift apart by
200 µs per second, or 48 µs over the run.

The two controllers that can initiate startup (the **coldstarters**)
continue to send synchronization frames in their designated slots.
Each receiver compares expected and actual arrivals in two ways.

* **Offset.** How far away is the next cycle boundary from where it
  should be? The controller adjusts the end of the odd cycle.
* **Rate.** How quickly is that difference changing? Measurements
  from paired even and odd cycles adjust the rate of later cycles.

Correct the offset alone and a fast clock will soon pull ahead again.

.. figure:: ../../wakeup/doc/figures/passive-bus.png
   :align: center
   :alt: Qtenv canvas showing two coldstarters and a third ECU connected through three passive taps on A.

   Both oscillator configurations use the same passive bus and exchange
   synchronization frames between ECU 0 and ECU 1 on A.

For each cycle count, subtract the earliest of the three ``cycleStarted``
timestamps from the latest. Use the same 16 consecutive cycle counts
(24–39) in both runs. By cycle 24 the third ECU has had 16 cycles to settle
after reaching normal active in cycle 8.

Results
-------

.. figure:: media/synchronization.png
   :align: center
   :alt: Cycle-start spread over cycles 24 through 39. The nominal curve stays at 0.025 microseconds. The drifting case alternates between about 0.136 and 0.237 microseconds.

   The two traces show the spread across all three ECUs at each cycle start.
   With drift, the spread alternates between even and odd cycles and remains
   below 0.237 µs in this window.

.. list-table:: Phase spread across ECUs in cycles 24–39
   :header-rows: 1

   * - Configuration
     - Oscillator drift by ECU (ppm)
     - Minimum spread (µs)
     - Maximum spread (µs)
   * - ``NominalClocks``
     - 0, 0, 0
     - 0.025000
     - 0.025000
   * - ``OscillatorDrift``
     - −100, +100, 0
     - 0.135618
     - 0.236968

To interpret the spread, compare cycle starts with the same cycle number. A
small spread means the controllers begin that cycle near one another. It
does not mean that their oscillators have become identical or that every
individual frame has zero delay.

The drifting cluster stays within about 0.237 µs in this observation window.
For scale, free-running clocks starting together would separate by about
15 µs over the 15 intervals between those 16 samples. The free-running
number is a calculation from the configured relative drift. Plot the
measured spreads by cycle with ``python3 ../analyze.py synchronization``.

.. admonition:: Exercise · Estimate free drift

   Starting together, how far apart would clocks at −100 and +100 ppm
   move in one 5 ms cycle without correction?

   **They would separate by about 1 µs.** Their relative rate difference
   is 200 ppm, so 5 ms × 200 / 1,000,000 = 0.001 ms. Compare this
   estimate with the measured spread in the table, which includes modeled
   corrections and does not start from the same hypothetical clock state.

Run the configurations
----------------------

Run from ``showcases/flexray/synchronization``.

.. code-block:: sh

   rodas --release -u Cmdenv -c NominalClocks -r 0
   rodas --release -u Cmdenv -c OscillatorDrift -r 0

Scripted runtime drift steps
----------------------------

In a second comparison, ``ScenarioManager`` changes ECU 0's oscillator
frequency after startup. The changes occur in network idle time (NIT),
the quiet interval at the end of a cycle.

- ``NominalReference`` leaves all three clocks unchanged.
- ``FrequencyStep`` steps ECU 0 to ``+100 ppm`` at ``107.034 ms`` (cycle 16 NIT).
- ``TemporaryFrequencyStep`` steps ECU 0 to ``+100 ppm`` at ``107.034 ms`` and
  restores ``0 ppm`` at ``127.034 ms`` (cycle 20 NIT).

Both changes briefly increase the spread to about 1.026 µs. Compare
the final ``rateCorrection`` values. The controller still compensates
for the permanent change, while the correction returns to zero after
the temporary change. Run the three cases below and use
``python3 ../analyze.py synchronization-steps`` to plot the response.

.. figure:: media/synchronization-steps.png
   :alt: Cycle-start spread and clock corrections after a sustained or temporary frequency change.

   The peaks mark changes in oscillator frequency. Follow the corrections
   after the peaks to distinguish the two runs.

.. code-block:: sh

   rodas --release -u Cmdenv -c NominalReference -r 0
   rodas --release -u Cmdenv -c FrequencyStep -r 0
   rodas --release -u Cmdenv -c TemporaryFrequencyStep -r 0

:download:`Simulation configuration <../omnetpp.ini>`.

Continue to :doc:`../../scheduling/doc/index` to see how aligned cycles
carry data in static and dynamic slots.
