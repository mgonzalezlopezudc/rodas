41. Reproducing and reviewing evidence
========================================

.. figure:: figures/landscapes/review.webp
   :alt: A reviewer compares two timing traces at a window overlooking a
         coastal road. The nearer car’s brake lights glow at sunset.
   :align: center
   :width: 100%

You have been asked whether a passing CAN test proves that the following
car can respond to a warning. Write the narrowest conclusion supported by
the evidence, then identify the first missing observation on the path to
the brakes.

Read a result backwards
-----------------------

1. In `test status <https://github.com/mgonzalezlopezudc/rodas/blob/main/tests/STATUS.md>`_, locate the execution record,
   date and build. The `26 December 2026 follow-up <https://github.com/mgonzalezlopezudc/rodas/blob/main/tests/reports/black-box/12/followup/README.md>`_
   records local changes to ``85c6f4a52f0c``. Its 198 native fixtures passed
   in both debug and release. A later focused run covers its own selection.
2. Open the `per-fixture results <https://github.com/mgonzalezlopezudc/rodas/blob/main/tests/reports/black-box/12/followup/native.csv>`_
   and locate ``Iso11898AcceptanceFilter.test``. Check the report's
   `input hashes <https://github.com/mgonzalezlopezudc/rodas/blob/main/tests/reports/black-box/12/followup/inputs.sha256>`_
   for the changed inputs. For a repeat, preserve the base revision, local
   changes, dependencies, selected run, build mode and raw verdict.
3. Filter the `claim register <https://github.com/mgonzalezlopezudc/rodas/blob/main/tests/quality/claims.csv>`_ by that
   path. The row ``can-012`` protects the configured mask as a regression.
   The row ``can-013`` supports the reviewed acknowledgment rule for this
   receiver. Compare the `review record <https://github.com/mgonzalezlopezudc/rodas/blob/main/tests/quality/reviews.csv>`_
   with the source you actually have. The register can change after a run.
4. Read the `review history <https://github.com/mgonzalezlopezudc/rodas/blob/main/tests/reports/README.md>`_ for controls
   that challenged the checks. If an input differs, repeat the relevant
   experiment before attaching the result to your revision. The
   `native fixture instructions <https://github.com/mgonzalezlopezudc/rodas/blob/main/tests/README.md#native-fixtures>`_
   describe the prerequisites and runner.

**A defensible conclusion.** With this mask and these two offers the test
checks a single upward delivery of ``0x205`` and an acknowledgment from
the sole receiver in each window. It ends at the receiver interface.
You still need to see the application issue the command.

Final investigation · Why did the speed stay the same?
------------------------------------------------------

Return to the car on the opening page. Suppose a radio trace shows
delivery of a warning, but the rear car still travels at 15 m/s at
1,000 ms. Use a 100 ms traffic step. Keep the warning identity and
vehicle identity with each timestamp. Predict the first missing link in
the chain before reading the following decision table.

.. list-table::
   :header-rows: 1

   * - Observation to request
     - What would explain the sample?
   * - Application decision on this warning
     - Rejection ends the path. Record the reason, such as an event outside its relevance area.
   * - Command release, actuator receipt and speed request
     - An accepted event with no command points to response policy. An issued command absent at the actuator points to the onboard path.
   * - Traffic submission and next snapshots
     - A request at 902.146 ms misses 900 ms. Submission at 1,000 ms can first affect 1,100 ms.
   * - Requested target, leader constraint and matched run without the warning
     - If traffic already imposes the same or a lower speed, a valid submitted command may add no visible change.

**Design a control.** To test the missed-step explanation, hold the
layout, road, traffic step and seeds fixed. Move the incident from 898
to 895 ms in the domain layout. Check that the actuator crosses the
900 ms boundary, that both requests were accepted and that the first
lower sample moves from 1,100 to 1,000 ms. The two rows of
:doc:`the phase study </research-guide/ch-phase>` let you check the
timing prediction.

**Check your prediction.** In the domain layout an incident at 898 ms
reaches the actuator at 902.146 ms. Move the incident to 895 ms and it
arrives at 897.146 ms. Those 5 ms put the two commands on opposite sides
of the 900 ms update. The first lower speed sample moves a full traffic
step earlier. Seeing 15 m/s at 1,000 ms alone could never tell you
whether the warning was lost or the command was waiting for that update.

If the car is constrained, repeat with the same
leader trajectory and no warning to isolate its contribution.

**What remains open?** Even a correct prediction of the first speed
sample leaves the stopping distance and the risk of collision open.
Establish a complete trajectory, the other vehicle's motion and the
limits of the model before making either inference. That is how a
question about one packet becomes a question about a vehicle.

Use the :doc:`topic routes </reference/topics>` to repeat this investigation
with a different protocol, or find the :doc:`configuration and output
</reference/configurations>` for a new comparison.
