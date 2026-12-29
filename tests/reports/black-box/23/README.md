# Transport reassembly and PC5 selection deadlines

On 29 December 2026 four independently reviewed files covering ten claims passed in debug and release on extended INET. A malformed ISO-TP Single Frame arrived between the first and last pieces of a valid message. The receiver delivered the complete eleven bytes, followed by a valid six-byte message. A separate SOME/IP receiver kept its partial message when a segment with a different message type arrived.

The tests run against a working tree based on `c0bca707`. The [input hashes](inputs.sha256) identify the source and test snapshots. The [claim register](../../../quality/claims.csv) and [reviews](../../../quality/reviews.csv) identify each test's reviewed expectations. Each file received a separate fresh black-box review with GPT-6.2 Sol at medium effort. Reviewers derived the observable results from the test and its references before comparing the claims. They had no implementation or run output. Execution and the independent [peer comparisons](../../conformance/interop.md) provide separate evidence.

## What fails the checks?

| Fixture | Stimulus and required outcome | Limit |
| --- | --- | --- |
| [Extended reply](../../../protocol/isotp/Iso15765ExtendedReply.test) | Two runs send to address 55 hex. The grant must use 33 or 77 hex at both transport egress and the raw peer. A length of seven with room for six must neither leak data nor cancel reassembly. | Both upper observations count deliveries through 40 ms. The raw peer verifies payload bytes but does not count duplicate grants or check the CAN identifier. |
| [Single Frame lengths](../../../protocol/isotp/Iso15765SfLengths.test) | Four runs cross normal and extended addressing with padded and optimized short frames. Each run observes all 33 inputs and exactly 16 ordered deliveries in 99 ms. | The fixture checks ingress bytes and transport deliveries. It samples both ends of each FD range and adjacent invalid values. Repeated filler and data can hide some extraction offsets. |
| [SOME/IP types](../../../unit/SomeIpMessageTypes_1.test) | For each of five base types, compare two complete generated datagrams with literal vectors. Inject the first piece, a foreign final piece and the correct final piece. Only the last may produce a complete message. | One size and one foreign type per configuration. The fixture observes serialization and reassembly directly, without UDP. |
| [PC5 window](../../../misc/cellular/check_window.py) | At slot 810, check the exact slot and subchannel pairs, the reset decision and the selected resource or drop for four configurations. | Covers one missed slot, two pool bitmaps and budgets of 3 and 6 ms. It stops before reception. |

A subtlety in the length test concerns the first two protocol control bytes. On a twelve-byte FD frame, the first must contain the escape value zero. If a deliberately invalid first byte is followed by a second byte that is also invalid, a decoder can ignore the first byte entirely and still reject the example. Independent review caught this ambiguity. The final input uses `04 08`, since eight is a legal escaped length in both addressing modes.

The SOME/IP error response travels through a second receiver in descending offset order. The tail carries return code 1 and the prefix carries 2. Completion must report 2, the code from the last arrival. This artificial mismatch distinguishes the two possible sources of the result. A conforming sender preserves the original code on every piece. The register therefore treats the mismatch as a receiver regression control.

## Execution and controls

All [213 native fixtures](native.csv) passed in extended release. The runner exercised 210 existing files in batches. Because the core library was rebuilt during the run, the first 100 were repeated with the rebuilt library. The three new native fixtures ran separately. Debug coverage was limited to the new fixtures and selected neighboring checks.

An isolated release build contained three deliberate faults. Replying to the local address failed the outgoing grant check in both runs. Bypassing the Single Frame length comparison produced a seventeenth delivery in each of four runs. Accepting a foreign SOME/IP type failed the mixed-type check. These controls demonstrate that the fixtures detect those specific mistakes.

The [four PC5 summaries](window.txt) matched in debug and release on both stock and extended INET. The stock runs used the rebuilt adapter with a previously built core, so they provide no evidence for the transport changes. At 3 ms both configurations report two candidates. The optional minimum moves them from slot 812 to 813, which ends after the deadline. The sender drops the packet. See the [5G-LENA comparison](../../conformance/interop.md#when-the-two-pc5-selectors-disagree) for the independent selection result.

An extended release run with the default window passed 34 cellular cases in the development workspace, including eight recovery cases outside this revision. The Python suite passed 106 tests.

## Reproduction

Use the [extended build](../../../../README.md#extended-framework) with OMNeT++ 6.5.0 and INET base `413f502e0db5`, including its prepared protocol library. From the repository root, build both modes and run the three fixtures.

```bash
source setenv
for mode in release debug; do
    make -j2 MODE="$mode" || exit 1
    MODE="$mode" tests/run-test tests/protocol/isotp/Iso15765ExtendedReply.test \
        tests/protocol/isotp/Iso15765SfLengths.test tests/unit/SomeIpMessageTypes_1.test || exit 1
done
```

The two protocol fixtures require per-run verdicts. The unit fixture raises a runtime error on failed comparisons even when assertions are disabled. The [standards assessment](../../conformance/README.md) explains which results depend on a model profile or a missing specification.


With the matching Simu5G adapter built and the INET and Simu5G environment active, repeat the PC5 checks from the repository root.

```bash
python3 tests/misc/cellular/check_window.py --mode release
python3 tests/misc/cellular/check_window.py --mode debug
python3 tests/misc/cellular/check.py --mode release
```
