39. Establishing model fidelity
================================

.. figure:: figures/landscapes/fidelity.webp
   :alt: Two engineers compare a mechanical stopwatch with an electronic timer
         beside a test car.
   :align: center
   :width: 100%

Suppose two builds produce identical timestamps. A shared error could
produce that agreement. Look for an expectation derived independently of
the code that generated the result. Choose the comparison according to
the decision you need to make.

Calculate a cycle
-----------------

For Basic Configuration 1a in the
`FlexRay schedule <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/project/evidence/model/flexray/notes.md>`_,
assume no node sends in the dynamic segment. Its empty slots still
consume time. Add the durations from left to right.

.. container:: message-path

   Accounting for one FlexRay cycle

   #. **Static segment** 85 reserved slots × 35 µs = 2,975 µs
   #. **Dynamic segment** 219 empty minislots × 9 µs = 1,971 µs
   #. **Symbol window** 40 µs for protocol symbols
   #. **Network idle time** 14 µs for clock adjustments

   The four durations add up to 2,975 + 1,971 + 40 + 14 = 5,000 µs.

This predicts a nominal 5 ms cycle. Clock corrections can alter individual
intervals. To check whether the three controllers keep time together,
group their ``cycleStarted`` observations by cycle number. Subtract the
earliest from the latest within each group. Take the largest such spread
over cycles 24 through 39. Combining observations across adjacent cycles
would introduce almost a whole cycle of apparent error.

The `saved FlexRay results <https://github.com/mgonzalezlopezudc/rodas/blob/main/doc/project/evidence/model/flexray/results.md>`_
at revision ``edaec485`` report a maximum of 0.236968 µs for
``PassiveBus``, below the example's 3 µs target. Those release measurements
use OMNeT++ 6.5.0, INET 4.8.0, run 0, seed set 0, a 240 ms horizon and
1 fs resolution. The arithmetic checks the schedule budget. The spread
checks agreement between simulated clocks. Neither measures electrical
signals on a physical bus.

Compare two implementations
----------------------------

Move to the radio path in :doc:`/developers-guide/ch-its-g5`. Vanetza is
another implementation of vehicular communication protocols. The
`exchange guide <https://github.com/mgonzalezlopezudc/rodas/blob/main/tests/protocol/itsg5/vanetza-interoperability.md>`_
pins the peer to ``12eb84d6fac022d1b5d942bad08707a0c9a1291a``.

* **Replay.** Feed stored peer bytes to RODAS. For a single-hop
  Cooperative Awareness Message (CAM), check delivery on Basic Transport
  Protocol port 2001, sender identity and position. This can catch a
  decoder that silently moves a field.
* **Fresh exchange.** Run the separate driver. It checks freshly produced
  peer bytes against the saved fixtures and supplies outgoing RODAS bytes
  to a Vanetza receiver. For an event warning, check port 2002, the action
  identifier and the event position inside the configured scenario.

Both sides use unsigned GeoNetworking version 1 for this exchange. A
successful result would still leave newer relay policies, congestion
control and propagation on a real road untested.

**Exercise.** A change affects only the bytes RODAS writes for the CAM
sender identity. Which comparison could expose the change?

**Answer.** Incoming replay can still pass. Inspect the new outgoing
bytes and the identity decoded by the independent receiver. Check the
peer version before interpreting disagreement. Now decide which
simplifications you can afford in :doc:`ch-limits`.
