# Review 45 follow-up · CAN sampling and CPM processing

Revision `6d6ffe09ace5f2fe097aa9c738cabcf6358a11a2` changed the CAN
receiver sampling cache and the collective perception message (CPM)
codec. The [original results](../executions.csv) remain tied to
`3ac42eea`. Replaying every row whose input groups include `can` or
`its` produced [292 passing invocations](executions.csv) across 158 files.
The 133 native fixtures ran in both builds. A further 25 scenario
checkers ran in release and the signals checker also ran in debug.
The other 233 invocations in the original ledger retain matching
dependencies. The new ledger also corrects the three native LIN fixtures
that the original ledger grouped with ITS traffic. They now track the LIN
implementation and native runner. No claim or verdict changed.

The [receiver clock fixture](../../../../protocol/can/Iso11898ReceiverClocks.test)
again distinguished the two monitor positions. The facilities comparison
decoded the 65-byte CPM and rejected both controls. The repeated
[Vanetza exchange](../../56/exchange.csv), [Linux transfers](../../57/linux.csv)
and [CanNm withdrawal observations](../../55/withdrawal.csv) matched the
series results. These auxiliary repeats are separate from the ledger.

Use the [Review 45 environment](../README.md#reproduction) and replace
`out/r45` with `out/r45b` in the peer preparation commands. For the native
batch, select the unique `.test` paths from the release rows in this
ledger. Run each recorded scenario command in its indicated mode.
The [input groups](dependencies.csv) and [input hashes](inputs.sha256)
describe this replay. Historical runs still report changed inputs.
For each file and mode, inspect the last record in matrix order.
