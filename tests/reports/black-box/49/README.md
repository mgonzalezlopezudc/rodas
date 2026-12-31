# Review 49 · Descending SOME/IP-TP responses

**Gap cancellation is verified at the assembler output for the two
48-byte cases.** The [new response fixture](../../../unit/SomeIpTpReverse_1.test)
supplies a final suffix at offset 32 and then skips directly to zero.
Neither a late middle nor another prefix produces a result. Offsets
32, 16 and 0 in a new session produce all 48 original bytes, the response
type, return code and all four identifiers. Both conflict settings pass.
The [forward request](../../../unit/SomeIpTpIsolation_1.test) separately
checks another client's survival. Together they support the bounded
[00749 verdict](../../conformance/someip.csv).

Two 32-byte spans share positions 16–31. Equal overlap completes under
either setting. Changing just byte 16 or 31 produces the later prefix's
value by default and no output with cancellation enabled. Replaying
the pair produces no additional result. A new session completes.
A receiver that always favors the lower offset could pass these descending
overlaps. Retain the ascending controls and test a chain of three
overlapping spans before broadening 00752.

The [runs](../45/executions.csv) include release and debug for the new
fixture and the existing sender policy, type, boundary and isolation
controls. Constructed frames at one instant cannot establish socket
dispatch, expiry or deallocation. The [check designs](../../../../doc/project/evidence/protocol/someip-tp/checks.md)
separate these receiver observations from serialized wire requirements.
