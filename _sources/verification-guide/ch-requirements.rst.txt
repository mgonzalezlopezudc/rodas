35. Reading a protocol specification
======================================

.. figure:: figures/landscapes/requirements.webp
   :alt: An engineer consults a technical manual beside two devices connected
         by a cable.
   :align: center
   :width: 100%

What would convince you that a receiver had broken an acknowledgment
rule? Start with a case in which it has no other reason to stay silent.
Give it a valid frame, make it the sole receiver and let it participate
normally on the bus. A damaged frame or a controller configured only to
listen would change the question.

Find the applicable rule
------------------------

Open the `CAN evidence map <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/project/evidence/model/can/conformance.md>`_.
The review dated 23 December 2026 starts from ``d89316617d`` and includes
later timing changes. Use its table as an index. The row covering
priorities, filters and recovery points to several tests. Its last column
lists interfaces that fall outside the evidence. Follow the acceptance
filter link and find ``can-013`` in the
`claim register <https://github.com/mgonzalezlopezudc/rodas/blob/main/tests/quality/claims.csv>`_.

Record the edition (ISO 11898-1:2024), the cited clauses (6.6.14 and
6.5.4), the receiver role and the condition under review. The register
interprets these clauses as requiring acknowledgment to remain enabled
when acceptance filtering suppresses upward delivery. Use the cited
edition to assess a new role or exception. A project assessment covers
only the conditions it examined.

Calculate the expected deliveries
---------------------------------

The configured filter is ``0x200/0x7F0``. A one in the mask selects a bit
for comparison. Ignore the lowest four bits and compare the remaining
bits of each identifier with the masked reference.

.. code-block:: text

   reference   0x200 & 0x7F0 = 0x200
   frame A     0x205 & 0x7F0 = 0x200    matches
   frame B     0x305 & 0x7F0 = 0x300    differs

Predict one upward delivery of ``0x205`` and an ACK from the receiver for
each valid frame. A missing ACK for B would contradict the prediction
even if the host received exactly the expected packet. Conversely,
delivering both packets would violate the configured selection even if
the ACKs were perfect. The particular mask syntax is a model choice.
The two predictions need separate evidence.

Choose a probe
--------------

The bus exposes ``canAckContributor``. In untimed operation it identifies
eligible ports at the decision. With timed ACKs it identifies eligible
pulses reaching the transmitter when it samples. ``canAckSample`` reports
the sampling transmitter and level. A record of a scheduled pulse alone
cannot tell you whether it reached the transmitter in time.

**Exercise.** Change the second identifier to ``0x20F`` on paper. Could
this pair expose a receiver that withholds ACKs only on rejected frames?

**Answer.** Both identifiers now match. The defect could pass undetected.
Keep the rejected identifier and read
:doc:`/developers-guide/ch-test-management` to see how the test separates
the two decisions.
