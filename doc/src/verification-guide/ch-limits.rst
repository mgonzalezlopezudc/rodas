40. Stating model limitations
==============================

.. figure:: figures/landscapes/limits.webp
   :alt: An observer records the queue as four cars approach a narrow stone
         bridge.
   :align: center
   :width: 100%

Can we replace the rear car's gateway with a constant delay? If the study
asks when a single isolated command arrives, calibrating a delay might be
enough. If it asks which command reaches the brakes during a burst, first
check what the simplified gateway remembers.

Build a counterexample
----------------------

In :doc:`/design-guide/ch-gateways`, the ``GatewayQueue`` experiment gives
the gateway 3 ms of service per frame and space for two frames, including
the one being served. The accepted frames spend 3, 5 and 6 ms there. Frame
3 arrives while the gateway is full. A fixed delay equal to the mean
of the three observed residence times is 14/3 ms. Try it on all four
arrivals. Times below are in milliseconds.

.. list-table::
   :header-rows: 1

   * - Frame
     - Arrival
     - Queue departure
     - Fixed-delay departure
   * - 1
     - 50.218
     - 53.218
     - 54.885
   * - 2
     - 51.218
     - 56.218
     - 55.885
   * - 3
     - 52.218
     - Dropped
     - 56.885
   * - 4
     - 53.218
     - 59.218
     - 57.885

The last column is a calculation rounded to the nearest microsecond.
The queue column follows the `routing example <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/gateway/routing.md>`_.
Both models have the same mean delay among deliveries. Only one preserves
the number and identities of the commands. At 53.218 ms the ordering of
departure and admission also matters.

**Exercise.** Count an arrival as successful only if it leaves within
5 ms, including equality. Keep dropped frames in the denominator. Which
decision could change?

**Answer.** The queue gives two successes in four attempts. The fixed
delay gives four. A designer using a three-in-four acceptance threshold
would choose differently. The deadline and threshold are illustrative.
The conclusion applies to this burst and service policy.

Test the limit
--------------

Choose a second burst before adjusting the delay. Vary interarrival time
across the 3 ms service time, keep capacity fixed and report loss by
identifier as well as residence time. For a FlexRay destination, also
record the version sampled at each opportunity. A constant delay can
change which update catches the slot even when no work is lost. Consult
the `FlexRay timing assumptions <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/project/evidence/model/flexray/notes.md>`_
before deciding what to preserve.

The `model fidelity research questions <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/research/fidelity.md>`_
go further. If a simulation switches to a simpler model mid-run, who owns
the frame in service and the one waiting? Demand an accounting of both
before comparing results. This is a proposed investigation. In
:doc:`ch-review` we will separate such proposals from observations that
already have an execution record.
