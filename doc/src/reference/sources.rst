Sources, evidence and history
==============================

Start with the chapter that explains a decision. Use the linked records
below when you need an exact input, a historical comparison or a way to
recreate a figure. Repository links to the main branch follow later edits.
For this edition use `the source snapshot <https://github.com/mgonzalezlopezudc/rodas/tree/11c27e61cadb>`_
for the underlying examples and evidence.

How strong is a result?
-----------------------

Start with :doc:`/verification-guide/ch-review`. The
`test management guide <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/project/guide/test-management.md>`_
is also Chapter 36 of this book. For the CAN filter, find
the two rows by fixture path in the `register <https://github.com/mgonzalezlopezudc/rodas/blob/main/tests/quality/claims.csv>`_.
Read the scope of each verdict, then match it to a dated execution in
`test status <https://github.com/mgonzalezlopezudc/rodas/blob/main/tests/STATUS.md>`_ and a
`review report <https://github.com/mgonzalezlopezudc/rodas/blob/main/tests/reports/README.md>`_. The
`review procedure <https://github.com/mgonzalezlopezudc/rodas/blob/main/tests/quality/README.md>`_ explains how a
reviewer records a changed test or claim.

Find the source edition and its assessed behaviors in the
`standards inventory <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/project/evidence/standard/index.md>`_.
Use the `CAN map <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/project/evidence/model/can/conformance.md>`_
for clause-level evidence. For FlexRay, follow the
`feature list <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/project/evidence/protocol/flexray/features.md>`_,
`standards profile <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/project/evidence/protocol/flexray/standards.md>`_,
`checks <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/project/evidence/protocol/flexray/checks.md>`_ and
`verification record <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/project/evidence/protocol/flexray/verification.md>`_
in order. The `protocol catalog <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/project/evidence/standard/flexray/protocol-3.0.1/catalog.md>`_
and `electrical layer catalog <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/project/evidence/standard/flexray/epl-3.0.1/catalog.md>`_
identify the reference material. The
`model notes <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/project/evidence/model/flexray/notes.md>`_ and
`measured results <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/project/evidence/model/flexray/results.md>`_
describe the simulator's choices and outcomes.

Which questions are still open?
--------------------------------

Use :doc:`/research-guide/ch-experiment` to turn one of the proposed
studies into a falsifiable prediction. The
`research index <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/research/README.md>`_ and
`review log <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/research/review-log.md>`_ give
the status and source of each proposal.

* For onboard decisions compare `timing <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/research/timing.md>`_
  and `vehicle architecture <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/research/vehicle.md>`_.
* For missed updates compare `radio access <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/research/radio.md>`_
  with `awareness <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/research/awareness.md>`_.
* For road outcomes compare `traffic <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/research/traffic.md>`_
  and `merging <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/research/merge.md>`_.
* For a change to the simulation itself, read
  `model fidelity <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/research/fidelity.md>`_
  alongside :doc:`/verification-guide/ch-limits`.

How was the scene made?
------------------------

Follow the `visualizer guide <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/visualization.md>`_
to match packets in Qtenv. Use the
`traffic light map <https://github.com/mgonzalezlopezudc/rodas/blob/main/showcases/mobility/sumo/trafficlights/README.md>`_
and `moving stations <https://github.com/mgonzalezlopezudc/rodas/blob/main/showcases/wireless/itsg5/sumo/README.md>`_
to relate the radio display to the road. Compare obstruction by
`vehicles <https://github.com/mgonzalezlopezudc/rodas/blob/main/showcases/wireless/itsg5/coverage/README.md>`_ with
`building footprints <https://github.com/mgonzalezlopezudc/rodas/blob/main/showcases/wireless/sumobuildings/README.md>`_.

For recorded scenes, use the `warning replay <https://github.com/mgonzalezlopezudc/rodas/blob/main/showcases/wireless/itsg5/replay/README.md>`_,
`A Coruña capture procedure <https://github.com/mgonzalezlopezudc/rodas/blob/main/showcases/wireless/itsg5/acoruna3d/doc/media/README.md>`_,
`Salzburg scenario <https://github.com/mgonzalezlopezudc/rodas/blob/main/showcases/wireless/itsg5/salzburg/README.md>`_
and `Salzburg media instructions <https://github.com/mgonzalezlopezudc/rodas/blob/main/showcases/wireless/itsg5/salzburg/doc/media/README.md>`_.
The opening illustrations have a separate
`prompt history <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/src/rodas-coast-prompts.md>`_.
Chapter artwork and prompts share the
`landscapes directory <https://github.com/mgonzalezlopezudc/rodas/tree/main/doc/src/users-guide/figures/landscapes>`_.

Which version does this describe?
----------------------------------

The `CAN <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/can-implementation-summary.md>`_,
`FlexRay <https://github.com/mgonzalezlopezudc/rodas/blob/main/showcases/flexray/implementation-summary.md>`_ and
`ITS-G5 <https://github.com/mgonzalezlopezudc/rodas/blob/main/showcases/wireless/itsg5/doc/implementation-summary.md>`_
summaries in the source snapshot were last updated on 26 December 2026.
Use their architecture diagrams alongside the event traces in Part VI.
For current declarations open the `NED and message index <../ned/index.html>`__
and the `C++ index <../cpp/index.html>`__. The
`documentation guide <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/README.md>`_ explains how to build both.

Standalone RODAS selects a separate INET checkout. Check
:doc:`/COMPATIBILITY` before applying a note from the original INET
branch. The migration notes cover
`destination areas <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/src/migration-guide/development/geonetworking-destination-areas.rst>`_,
`the request-to-send format <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/src/migration-guide/development/ieee80211-protected-rts-mode.rst>`_
and `saved radio profiles <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/src/migration-guide/development/itsg5-feature-profiles.rst>`_.
The `release fragments <https://github.com/mgonzalezlopezudc/rodas/tree/main/doc/whatsnew>`_
record individual changes. Use :doc:`topics` to return to the corresponding
experiment.

Further experiments
-------------------

These examples were added after the source snapshot above. Use each
example's own settings and limitations when comparing its results.
Start with a question you encountered in the book.

* **Where does a gateway spend its time?**
  `Compare two access links <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/edge/README.md>`_,
  `batch CAN frames <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/acf/README.md>`_,
  `limit a camera burst <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/policing/README.md>`_,
  and `change the backbone schedule <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/backbone/README.md>`_.
* **Which events must happen before the door unlocks?**
  `Wake a LIN device <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/wakeup/README.md>`_,
  `follow the CAN request <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/management/README.md>`_,
  and `trace the combined path <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/recovery/README.md>`_.
* **When can a sleeping vehicle respond?**
  Check `when the CAN controller can acknowledge <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/readiness/README.md>`_
  and `trace the door unlock <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/unlock/README.md>`_.
* **Does a valid command arrive in time?**
  Follow `a counter through wraparound <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/freshness/README.md>`_
  and `an authenticated command across two buses <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/vehicle/README.md>`_.
* **What happens when a trailer reconnects?**
  `Inspect the address exchange <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/trailer/README.md>`_ and
  `interrupt a transfer <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/reconnect/README.md>`_.
* **Which inputs can a brake controller use?**
  `Import a vehicle description and an encounter <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/import/README.md>`_ and
  `check the delay of an authenticated command <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/authentication/README.md>`_.
* **What can a following car learn over the radio?**
  `Track a pedestrian <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/perception/README.md>`_,
  `receive temporary speed advice <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/ivim/README.md>`_,
  `compare a roadside sign <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/sign/README.md>`_,
  and `try a reserved radio resource <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/sidelink/README.md>`_.
