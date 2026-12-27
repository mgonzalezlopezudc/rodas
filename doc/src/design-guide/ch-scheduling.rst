15. Scheduling vehicle computers
=================================

.. figure:: figures/landscapes/scheduling.webp
   :alt: An engineer monitors a vehicle computer beside a clock. Two cables
         connect the computer to a parked car.
   :align: center
   :width: 100%

A processor can finish a command on time while the command is still waiting
for output. Separate the computation deadline from the eventual packet
release when budgeting the rear car's response.

In the `ECU scheduling example <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/ecu/omnetpp.ini>`_,
a periodic job starts at 0 ms, requires 6 ms of CPU and is due at 7 ms.
A foreground packet arrives at 2 ms, needs 2 ms and is due at 4 ms. Output
service adds 0.5 ms. Smaller priority numbers run first.

.. code-block:: text

   Interval (ms)    0–2        2–4          4–6        6–8
   Preemptive       periodic   foreground   periodic   periodic
   Nonpreemptive    periodic   periodic     periodic   foreground

   Foreground output runs separately at 4–4.5 or 8–8.5 ms.

With preemption the foreground finishes CPU service at 4 ms and leaves at
4.5 ms. The periodic job finishes at 8 ms, missing its 7 ms deadline.
Without preemption, the foreground waits until 6 ms, finishes at 8 ms and
leaves at 8.5 ms. It misses its CPU deadline. Both schedules use 8 ms of
CPU in the 12 ms run. Utilization alone cannot tell which deadline is met.

.. figure:: /experiments/ecu/schedule.png
   :width: 100%
   :alt: CPU jobs, deadline misses and packet departure under two schedules

   The foreground job completes sooner with preemption, while the periodic
   job misses its deadline. Output service follows CPU completion.

Run the comparison
------------------

Build the release with stock INET, source ``setenv``, and run in
``examples/automotive/ecu``. This isolated network does not use SUMO.

.. code-block:: sh

   rodas --release -u Cmdenv -c Preemptive -r 0 --result-dir=/tmp/cpu-preempt
   rodas --release -u Cmdenv -c Nonpreemptive -r 0 --result-dir=/tmp/cpu-block

Predict the output times above, then compare CPU completion, deadline miss
and send vectors. The `ECU lesson <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/ecu/README.md>`_
details the job IDs and the :doc:`gateway lesson </users-guide/ch-automotive-platform>`
puts processing in a bus path. The model uses one core, fixed execution
times and zero context-switch cost. A missed deadline records a miss and
does not cancel work. Queue overflow can prevent a completed job from
being sent, so a CPU completion count is not a delivery count.

For the design budget, add output and subsequent bus delay to the CPU
response. :doc:`ch-architecture` compares complete paths.
