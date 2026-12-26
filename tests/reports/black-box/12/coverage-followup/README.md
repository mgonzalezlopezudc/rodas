# Six coverage gaps from review 12

**The SOME/IP provider ignored a FindService request for any instance.** In both builds the provider received the request, then missed the reply deadline. The [provider](../../../../../src/rodas/applications/someip/SomeIpApp.cc) now accepts instance `0xFFFF` in a Find and advertises its concrete instance. A Find for a different service or a different concrete instance still requires silence. The client continues to select a concrete instance.

This follow-up addresses the [missing cases](../standards.md#which-cases-should-be-added) on top of RODAS `a070c41` on 26 December 2026. The [input hashes](inputs.sha256) identify the changes and the selected fixtures. Each of the six changed tests received a separate [black-box review](../../../../quality/reviews.csv). The [seven open questions](../../../../STATUS.md#open-claims) remain unresolved.

## What passed

The seven fixtures below and all 12 smoke scenarios passed in debug and release. The 106 Python checks and three feature migration checks passed once. In each build the runner verified 19 individual protocol verdicts. The VAM unit test separately required its completion message. All six protocol fixtures used seed set 0. The time limits below are simulation limits, and a protocol verdict can end a run earlier.

| Fixture | Runs and limit | What the observations distinguish |
| --- | --- | --- |
| [ISO-TP wrong sequence](../../../../protocol/isotp/Iso15765WrongSequence.test) | 0–1, 41 ms | A raw peer skips 1 or repeats 15 when 0 is due. The receiver reports one wrong-sequence error. Supplying the expected frame afterwards cannot complete the failed transfer. Only a fresh 13-byte message reaches the application. This observes the diagnostic signal and delivery, leaving the upper-layer error primitive unverified. |
| [SOME/IP provider](../../../../protocol/someip/SomeIpProvider.test) | 0, 81 ms | For service `0x1234`, instance 7 answers both the wildcard and exact match. Instance 8 and a wildcard for service `0x1235` get no reply. Two sequential calls change all four request ID bytes. Each reply must preserve the corresponding ID and argument at transmission and reception. |
| [Existing SOME/IP discovery](../../../../protocol/someip/SomeIpDiscovery.test) | 0–8, 1.2 s | Existing directed and multicast cases cover availability, retries, expiry, restart, delivery and timeout behavior. |
| [CAN monitor](../../../../protocol/can/Iso11898ListenOnlyCrc.test) | 0–1, 6 ms | A flipped CRC bit causes detector indications at both receivers. The active peer requests a flag. The listen-only port stays silent and contributes no ACK to a later clean transmission. Disabling listen-only mode requires both actions. This observes model signals, without measuring a physical waveform. |
| [VAM codec](../../../../unit/VamCodec_1.test) | Unit test | Four [independent UPER vectors](../../../../protocol/itsg5/vam_vectors.py) match the checked-in bytes. The new 35-byte road worker and 44-byte rectangular cluster exercise selected fields before re-encoding. The vectors establish wire layout only. |
| [FlexRay startup](../../../../protocol/flexray/FlexRayTtdStartupChannelSelection.test) | 0–1, 80 ms | The earlier channel alternates between B and A. Its provisional grid must be selected. State 12 cannot follow that grid before truncation, and the trailing PHY must receive its complete copy. A second attempt checks the leading frame and controller progression. |
| [LIN schedule](../../../../protocol/lin/LinSchedules.test) | 0–2, 100 ms | With identical updates, reversing the sporadic list reverses both protected IDs and complete responses at 18 and 38 ms. The two original runs retain the wake comparison. |

The ISO-TP check follows ISO 15765-2:2024 §9.6.4.4 at the model boundary. The SOME/IP cases use AUTOSAR SD R24-11 requirement 00825 and SOME/IP R22-11 requirement 00704. CAN uses ISO 11898-1:2024 §6.6.20, FlexRay uses Protocol 3.0.1 §8.4.2 and LIN uses 2.2A §§2.3.3.3 and 9.2.4.2. VAM generation used ETSI TS 103 300-3 V2.4.1 and CDD revision `60799344`.

## How the tests failed under controlled changes

Each row describes an independent edit to a disposable copy. Both builds rejected each change. The SOME/IP provider failure above was observed separately with the initial wildcard probe before adding the second service mismatch.

| Change | Failure observed |
| --- | --- |
| Send the correct ISO-TP sequence instead of each malformed one. | Neither run observes the required error within 100 µs. |
| Expect the first SOME/IP request ID again in the second response. | The provider response fails its byte comparison. |
| Disable CAN listen-only mode in both runs. | The monitor requests an active error flag in run 0. |
| Expect pedestrian subprofile 3 instead of 2. | The pedestrian field comparison fails. |
| Expect rectangular semi-breadth 73 instead of 19. | The rectangular field comparison fails. |
| Delay the trailing FlexRay copy by 100 ns in run 1 only. | The PHY receipt at 5,129.525 µs is missing. The project runner caught this even when the first run satisfied the generic PASS check. The fixture now also rejects any FAIL marker directly in `opp_test`. |
| Restore LIN list order 1, 2 in the reversed schedule. | The 18 ms header carries `0xC1` instead of `0x42`. |

## Reproduce the selected runs

Use OMNeT++ 6.5.0 and the [extended environment](../../../../README.md) with INET tree `a89dc9f21ee31a6dc6c08a23764506a74545fb8c`. From the repository root in Bash, build each mode before running its tests.

```bash
set -e
sha256sum -c tests/reports/black-box/12/coverage-followup/inputs.sha256
python3 tests/quality/report.py
make check-python
python3 -m unittest discover -s tests/misc/featurestate
for mode in release debug; do
    make -j2 MODE="$mode"
    MODE="$mode" OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials' \
        tests/run-extended --wired-ned --reuse-probe-rules --reuse-launcher --jobs 3 --batch-generate --keep-going \
        tests/protocol/isotp/Iso15765WrongSequence.test \
        tests/protocol/someip/{SomeIpProvider,SomeIpDiscovery}.test \
        tests/protocol/can/Iso11898ListenOnlyCrc.test \
        tests/unit/VamCodec_1.test \
        tests/protocol/flexray/FlexRayTtdStartupChannelSelection.test \
        tests/protocol/lin/LinSchedules.test
    MODE="$mode" tests/smoke --jobs 2
done
```
