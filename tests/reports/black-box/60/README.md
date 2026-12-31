# Review 60 · CanTp and SOME/IP-TP boundaries

**Nine of the 46 partial assessments with pinned sources and only regression
evidence now have direct support for at least one condition.** Five move to
verified within their stated limits. Four remain partial. The [priority
list](priorities.csv) gives a next check for each original row, including
the other 37. The [current register](../../../../doc/project/evidence/conformance/status.md)
has 20 verified, 169 partial, 26 unresolved, nine optional and four missing
assessments. One newly verified profile row shares extended-address evidence with
an existing vehicle row. Two session requirements share one experiment.
Counts describe assessments. Several rows can share one observation.

## What changed the verdicts?

| Review 46 ID | Observation and scope |
| --- | --- |
| F094 | The [mixed addressing fixture](../../../protocol/isotp/CanTpMixedPadding.test) exchanges the roles of 0x55 and 0xaa on the same incoming CAN identifier. Each run checks ten inputs, both outgoing clear-to-send (CTS) frames and both upper deliveries through 40 ms. The CTS address follows the selected extension at the transport output. |
| F143 | The [extended flow status fixture](../../../protocol/isotp/ExtendedFlowStatus.test) already covers CTS, WAIT and overflow at a raw peer with targets 0x33 and 0x77. The profile now uses the same evidence as vehicle row F028. Its [previous release and debug replay](../45/6d6ffe09/executions.csv) still matches. |
| F118 | The [partition fixture](../../../unit/SomeIpTpPartition_1.test) compares every TP header word and data slice at one and two times the 1,392-byte limit and one byte either side. Each continuing response piece uses the full aligned capacity. Explicit limits of 16 and 1,376 are local controls. The [event capture](../../../misc/someip/check_policy.py) supplies separate UDP evidence. |
| F122 and F123 | A [receiver](../../../unit/SomeIpTpSession_1.test) holds a complementary span of session 65535. If it reused that span, the first piece of session 1 could finish the new response early. Both orders stay silent until the second piece and return exactly the new bytes. Session 2 then completes. Retaining the old session separately is permissible. |

The [CanTp source](../../../../doc/project/evidence/standard/autosar/cantp-r24-11/sources.csv)
is AUTOSAR CP R24-11, document 14, pp. 40 and 43–44. SWS_CanTp_00095
and 00283 distinguish the mixed address extension from the directional
extended target. SWS_CanTp_00059 and 00344–00347 support the padding
controls. The [SOME/IP source](../../../../doc/project/evidence/standard/autosar/someip-r22-11/sources.csv)
is AUTOSAR FO R22-11, document 696, pp. 51–56. The [catalog](../../../../doc/project/evidence/standard/autosar/someip-r22-11/catalog.md)
separates the maximum size, session handling and receiver obligations.

## Why four conditions remain partial

- **F029 and F095.** Crossing each extension with padding 0x00 and 0xff
  checks all four spare CTS bytes. Seven-byte Single and final Consecutive
  Frames each produce a local padding indication. An eight-byte replacement
  cannot complete the old transfer, while a fresh transfer succeeds.
  These observations leave CAN FD length rounding, the time of state removal
  and AUTOSAR error and routing callbacks open.
- **F126.** In [three-piece errors](../../../unit/SomeIpTpReturnCode_1.test),
  uniform codes 1, 2 and 3 survive either order. To distinguish arrival
  from position, assign those codes to offsets 0, 16 and 32. The result is
  3 ascending and 1 descending. That probe violates sender consistency
  under 00731. A receiver choosing the maximum or minimum according to
  direction could pass. Keep this distinction in the regression evidence.
- **F134.** Only a 16-byte continuing middle permits completion at the
  tail. Lengths 15 and 17 also stay silent after a late aligned middle,
  and a fresh session succeeds. Handling the gap or overlap at the tail
  could produce the same observations. These constructed frames leave
  wire truncation and general memory safety unassessed.

The same-buffer interleaving exclusion in 00750 (F130) does not require
two concurrent originals on one key. Keep it separate from session
replacement. The [SOME/IP-TP depth](../../../../doc/project/evidence/conformance/depth.md#someip-tp)
remains Survey pending the remaining mandatory boundaries.

## Claim mapping and reproduction

The [citation review](citations.csv) accounts for all 122 supported claims
without a direct role in [Review 46](../46/README.md). Twenty-seven now
link to existing CAN, FlexRay, CAM or BTP roles. The other 95 need a
different scope or a separate assessment. For example, observing a BTP
port at a receiving application cannot establish field order at the
transmitter. No existing test claim changed classification.

The [ledger](executions.csv) records the four independently reviewed
fixtures in both builds and two release scenario checks. The merge and
connected-vehicle checks exercise CAM sampling timestamps, including
held positions. Together with [Review 45](../45/README.md) and its
[follow-up](../45/6d6ffe09/README.md), current runs cover all 436
directly linked claims. Each run covers the fixture containing the claim.

The 77 original files pinned at the review base matched their SHA-256
digests. The local archive also contained IEEE 802.3-2022 and 802.3cg-2019
while their indexes were being prepared. The full archive inventory
therefore failed at that point. Neither file supplies evidence for the
changes above. To reproduce the inventory check, use an archive matching
the edition register at the revision under test.

Use the extended INET tree in [dependencies.csv](dependencies.csv),
OMNeT++ 6.5.0 and SUMO 1.25.0. Start at the repository root with the
[framework paths configured](../../../../README.md#build-on-linux).
Run the commands in the ledger after preparing the two builds.

```bash
set -e
export TMPDIR="$PWD/out"
D="$PWD/out/r60"
mkdir -p "$D/connected" "$D/merge"
source setenv
make -j4 MODE=release RODAS_BUILD=portable
make -j4 MODE=debug RODAS_BUILD=pch
```

For the native fixtures set
`OMNETPP_NED_PACKAGE_EXCLUSIONS="inet.examples;inet.showcases;inet.tutorials"`.
Leave those exclusions unset for the scenarios. Verify the [publication inputs](inputs.sha256) at the
review revision and compare the archived sources and INET tree.

```bash
sha256sum --quiet -c tests/reports/black-box/60/inputs.sha256
python3 _scripts/conformance-matrix.py --archive ../rodas-standards \
    --inet-tree "$(git -C "$INET_ROOT" write-tree)" --out "$D/matrix"
../standards-tools/bin/standards-inventory . --archive ../rodas-standards
../standards-tools/bin/standards-conformance .
```
