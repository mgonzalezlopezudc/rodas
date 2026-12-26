# Follow-up to the twelfth RODAS test review

**All 198 native fixtures passed in debug and release.** The runner now checks 389 individual runs per build. In the [original audit](../automotive-twelfth-review/README.md), running just one of 14 SUMO speed cases could still produce a passing file. Repeating that experiment now fails with one header observed instead of 14. A second experiment kept all 14 headers but skipped the final checks in runs 12 and 13. The runner identified both missing completion messages.

These results cover the local changes to RODAS `85c6f4a52f0c075ea4d9fcd51f88157b69b4d6d0` on 26 December 2026. The simulation models and the initial review baseline are unchanged. The [input hashes](inputs.sha256) identify the changed tests, helpers and register. The [native results](native.csv) list one row per fixture. A blank run count means the fixture used its own output expectations.

## What a pass establishes

| Check per build | Result |
| --- | --- |
| Named protocol verdict | 139 fixtures, 272 runs. Each selected run produced its own expected PASS. |
| Other completion messages | 24 fixtures, 117 runs. Every expected run appeared in order with its own marker. |
| Other native fixtures | 35 passed using their existing expectations, including the expected-error case. |
| Focused selections | The expected-error case passed with run 0, the speed fixture with runs 12–13 and ISO-TP with runs 0–1. |
| Smoke and traffic awareness | All 12 smoke scenarios and all five awareness configurations passed. |

The [runner](../../tests/run-test) checks the selected range independently of the aggregate `opp_test` result. A fixture can still print a message too soon. The canvas probes now verify the exact sequence of three or 102 sample times before reporting success. The FlexRay application probes check that their scheduled overflow, restart, synthetic input and policy callbacks completed. The [protocol tester](../../tests/protocol/support/RodasProtocolTester.cc) rejects unfinished timed exclusions, optional matches and counts. Untimed watches can still finish at shutdown.

The SUMO host, detector and ITS-G5 probes retain debug assertions and enforce the comparisons in release. The detector now checks speed at 0.5 and 13.1 s in addition to the queue sample at 4.4 s. In a release trace, the first roadside CAM arrived at 1.07573801868 s, after the departing module was already absent. The [ITS-G5 fixture](../../tests/misc/sumo/SumoItsG5.test) therefore requires a matching reception after removal. It establishes no continuity across removal.

## Controls

Each build produced **29 expected rejections and nine expected passes** in 38 targeted controls. The controls used disposable fixture copies, a temporary launcher override or a captured packet copy. The counts below exclude the ordinary suite and the focused selections above.

| Group | Rejected inputs per build | Passing controls per build |
| --- | --- | --- |
| Runner (5) | Force run 0 alone, declare two `-r` selections, omit speed arbitration checks in the full selection or in run 13 alone, swap the two FlexRay lifecycle programs. | None |
| Original CAN timing case (2) | Stop at 9,999 µs with a concurrent window open or 10,001 µs with an ordered exclusion open. | None |
| Ordered windows (11) | With simulation end at 50 ms, use a 50,001 µs window for each of `never`, `atMostOnce` and `anyNumberOfTimes`. Also put a timed exclusion behind an untimed watch. | Each of the three steps with a 49,999 or 50,000 µs window, plus one untimed exclusion alone. |
| [Concurrent window](../automotive-guard-followup/controls.py) (4) | Stop at 100 or 2,999 µs. | Stop at 3,000 or 3,001 µs. |
| Scheduled observations (6) | Stop each canvas probe at 1 ms. Omit the FlexRay overflow, restart persistence, synthetic input or policy callback individually. | None |
| SUMO (4) | Delay the host send beyond the run, omit the 300 ms host sample, suppress the post-removal CAM counter or raise the moving-speed threshold to 1,000 m/s. | None |
| Packet and timing checks (6) | Change the saved CAN packet tree, add 1 ns to the FlexRay suffix, replace SPATEM unknown 36001 with indefinite 36000, change a VAM prediction field, or flip the DENM ActionID origin and sequence separately. | None |

For the ordered boundary controls, the program in [the arbitration fixture](../../tests/protocol/can/Iso11898ArbitrationNoAck.test) was temporarily reduced to a watch on `ecuA.can[0].mac` for `packetReceivedFromLower`. The two transmitters generate no matching reception. A positive duration extending one microsecond beyond shutdown leaves the observation incomplete even though zero matches is allowed. The CAN retry check compares packet tree IDs, which permits copies of the original packet. The FlexRay check compares the duration of a received suffix with the sent duration minus the measured 4 µs offset.

## Review and reproduction

[Independent reviewers](../../tests/quality/reviews.csv) checked the final source and statements for each of 15 affected files. Twelve files changed source and three had claim-only changes. The register updates 39 existing statements and adds one for runner completion. The [register](../../tests/quality/claims.csv) has 308 supported claims, 662 regression claims and seven unresolved questions. The ISO 15765-2 preview could not be retrieved during this follow-up. The ISO-TP review checked the fixture and runner evidence. Its one grant travels from B to A and is observed at both endpoints. The [open standards questions](../automotive-twelfth-review/standards.md) remain open.

The local environment used OMNeT++ 6.5.0 build `261029-ccd51e11a4` and extended INET tree `a89dc9f21ee31a6dc6c08a23764506a74545fb8c`. The debug build emitted 19 hidden-overload warnings in INET headers (`MessageDispatcher.h`, `Radio.h` and `RadioMedium.h`). The release run emitted none.

With the [extended environment](../../tests/README.md) loaded and both modes built, run the following from the repository root in Bash. The 106 Python checks and three feature migration checks run once. The external Vanetza peer and the full set of scenario scripts were outside this follow-up.

```bash
set -e
sha256sum -c audit/automotive-twelfth-followup/inputs.sha256
make check-python
python3 -m unittest discover -s tests/misc/featurestate
mapfile -t fixtures < <(git ls-files 'tests/*.test')
for mode in release debug; do
    export MODE=$mode
    OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials' \
        tests/run-extended --wired-ned --reuse-probe-rules --reuse-launcher \
        --jobs 5 --batch-generate --keep-going "${fixtures[@]}"
    tests/smoke --jobs 3
done
python3 examples/automotive/awareness/check.py
python3 examples/automotive/awareness/check.py --debug
```
