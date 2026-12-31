# Review 67 · ISO-TP source and execution audit

**All 15 ISO-TP protocol fixtures passed in release and debug, with 62
selected runs in each mode.** The full ISO 15765-2:2024 text remains
unavailable. The local archive contains ISO 11898-1:2024 for CAN, and the
connected libraries searched did not yield the transport edition. The
[42 ISO-TP rows](../../../../doc/project/evidence/standard/iso/15765-2-2024/requirements.csv)
retain their verdicts and the profile has no declared depth. This replay
uses existing reviewed claims and changes no fixture.

## What the replay distinguishes

| Question | Observed behavior | Check against the complete edition |
| --- | --- | --- |
| Who limits WAIT? | [Five transfers](../../../protocol/isotp/IsoTpWaitLimit.test) cover sender budgets 0 and 2. [Repeated transfers](../../../protocol/isotp/IsoTpWaitRestart.test) cover 1 and 3. At the budget a later clear-to-send permits transfer. One excess WAIT causes the local overrun indication. | For F012, F025 and F194 check Table 19 and §§9.7 and 9.8.4. Separate the endpoint generating WAIT from the endpoint receiving it. Identify which side counts, when the count resets and which error each side reports. |
| Which address returns? | [Extended flow control](../../../protocol/isotp/ExtendedFlowStatus.test) uses peer targets 0x33 and 0x77 for clear-to-send, WAIT and overflow. [Mixed addressing](../../../protocol/isotp/CanTpMixedPadding.test) instead exchanges the selected extension. | For F018, F019 and F141 compare §10.3.4 with the adjacent formats. Separate a directional target from a shared extension. |
| What fills unused bytes? | [Link lengths](../../../protocol/isotp/IsoTpLinkLengths.test) distinguish short final slices, replacement and abort. The mixed fixture checks four unused grant bytes for two filler values. | For F020, F027 and F142 check §§11.3.2–3 by frame type, Classical or FD link and configured padding. Distinguish the permitted length, permitted contents and receiver reaction. |
| When does a timeout start? | [Timeout probes](../../../protocol/isotp/Iso15765Timeouts.test) separate initial submission from confirmation. [The deadline race](../../../protocol/isotp/IsoTpPciAndTiming.test) grants delivery 1 ps before the renewed 10 ms deadline. Equality and 1 ps after it time out. | For F016, F017 and F198 check Table 22, including N_Ar without confirmation. The accelerated timer and equality ordering are simulation choices. |

The identifiers follow [Review 46](../46/features.csv). Recheck the two
bounded verified observations first when the original is available.
F008 follows sequence number 1 through 15 and the wrap to zero
(§9.6.4.3, Tables 17–18). F015 checks one completed delivery after the
last Consecutive Frame (§9.8 and Figure 11). The remaining unresolved
questions include functional addressing, service primitives and interleaving.
The [CanTp subset](../../conformance/isotp-next.md) has its own AUTOSAR
basis. Neither it nor Linux behavior can settle the ISO questions.

## Reproduction

The [execution ledger](executions.csv) and [input hashes](dependencies.csv)
cover the prepared extended INET tree at RODAS `0e1b8f95`. After selecting
that installation and building both modes, run from the checkout root.

```bash
set -e
mkdir -p out
export TMPDIR="$PWD/out"
source setenv
export OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials'
for mode in release debug; do
    MODE="$mode" tests/run-test --jobs 3 --keep-going tests/protocol/isotp/*.test
done
```
