37. Detecting misleading results
=================================

.. figure:: figures/landscapes/blind-spots.webp
   :alt: A lamp glows beside a receiver on a workbench. A screen hides the
         other end of the circuit.
   :align: center
   :width: 100%

Suppose the test still reports success after someone removes a probe.
Would the same defect still be caught? You can answer by inventing two
receivers that agree at every remaining observation point.

Read the observations in the
`acceptance filter fixture <https://github.com/mgonzalezlopezudc/rodas/blob/main/tests/protocol/can/Iso11898AcceptanceFilter.test>`_.
Start with the stimulus. The sender must actually submit the two identifiers
at 1 and 3 ms. For each of the open intervals (1, 3) and (3, 5) ms, the
test counts one ``canPayloadBytesSent`` event at the sender and one
``canAckContributor`` event from port 1 on the bus. The nonoverlapping
windows let us attribute a contribution to one offer. They would need
rethinking if several transmissions shared a window.

Erase a column on paper
-----------------------

Keep the offers, completions and ACKs. Hide every receiver-side packet
observation. Compare these two hypothetical implementations.

.. list-table::
   :header-rows: 1

   * - Receiver
     - Sender completions
     - Port 1 ACKs
     - Hidden host deliveries
   * - Applies the mask
     - 2
     - 2
     - 0x205
   * - Ignores the mask
     - 2
     - 2
     - 0x205 and 0x305

Even a perfectly identified ACK cannot separate the rows. Restore the
receiver's ``packetSentToUpper`` signal. Counting only packets tagged
``0x205`` still leaves both rows possible. Count **all** upward packets,
including any without a tag, and require exactly one. Inspect its
``CanInd`` tag to establish its identity. Finally, check
``packetReceivedFromLower`` for ``0x305``. Now you have direct evidence of
the rejected identifier at the receiving MAC.

Ask whether the check ran
-------------------------

A check for no further deliveries needs an end time. The fixture watches
the total for 10 ms and gives the simulation 50 ms. A pass cannot rule
out a duplicate after the observation window. A premature stop could also
leave the check unfinished. Look for an explicit completion verdict in
the selected run.

In the `twelfth suite review <https://github.com/mgonzalezlopezudc/rodas/blob/main/tests/reports/black-box/12/controls.md>`_,
one SUMO speed run could produce a success message shared by 14 cases.
The `26 December 2026 follow-up <https://github.com/mgonzalezlopezudc/rodas/blob/main/tests/reports/black-box/12/followup/README.md>`_
on local changes to ``85c6f4a52f0c`` checked the run numbers and a marker
for each. It caught the experiment with 13 missing runs and another with
all 14 headers but two missing completions.

**Exercise.** Keep only the upper count and identifier. One packet arrives
with ``0x205``. Give two explanations for the absence of ``0x305``.

**Answer.** The filter could have rejected a received frame, or the second
frame might never have reached that receiver. Restore the lower observation
to separate them. If a probe and a timer fire together, the order in which
the simulator handles them can change the answer. Investigate that case in
:doc:`ch-boundaries`.
