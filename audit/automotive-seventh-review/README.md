# Seventh independent review of RODAS tests

**All 194 native fixtures passed in debug and release.** Of the 94 findings from [review six](../automotive-sixth-review/README.md), **76 were resolved**, 13 were partially addressed and 5 reference questions remain open. Independent reviewers identified 30 additional gaps across earlier and newly identified claims. In total, **48 claims across 40 files remain open**. A passing run establishes only what the fixture observes.

All 12 faulty regressions from review six now have passing checks and negative controls. The [finding register](findings.csv) pairs each earlier claim with the revised claim, change, control or evidence, and any remaining check. Filter by `status` to separate earlier issues from new findings. The [full assessment](assessments.csv) preserves all 900 IDs, adds four CAN and four radio claims and gives source lines, reasoning and references. The [execution record](runs.csv) identifies the final passing logs by SHA-256.

## What changed

* **CAN** — The fixtures track packet identity through arbitration, retry, delivery and confirmation. The fault-injection test retains attempted identities after delivery so a second copy cannot evade the check by changing its identifier. It checks XL payload bytes through the last burst. The error-counter experiment now varies the arbitration and dominant-bit markers independently. This distinguishes which marker drives each counter. Injecting those markers cannot establish how a real controller recognizes the wire condition.
* **FlexRay and SUMO** — The tests check timing boundaries, frame contents and wakeup behavior. The SUMO probes inspect both hosts during callbacks, distinguish stale traffic-signal information from expiry and verify antenna headings. Synchronous observations cover the callbacks exercised by the tests.
* **Transport, LIN and radio** — The runner counts every prepared run and positive verdict in a declared numeric protocol range. ISO-TP now delays a second grant past the 5 ms minimum separation. A sender using only the timer would send too early. The fixtures also check the first LIN header, RPC timeouts by session, ACK loss and retry timing, both copies of the NGV signaling field and each GeoNetworking filter operand.
* **Python** — Six scenario scripts and the platform checker reject optimized Python before it can skip assertions. The checks tie observations to the expected source, packet or vehicle. Multi-event runs now record the detail needed for those checks. The platform checker accepts the visualized network name while still matching the selected module and foreground command.
* **References** — The [standards notes](standards.md) explain the two unavailable ISO-TP provisions, the GeoNetworking and ACK ambiguities and the additional qualification on NGV CRC bit order. The platform optimization question is settled by a direct negative control.

**Two limits on the radio results matter for conformance.** The retry test checks a 94 µs model timeout where IEEE timing gives 85 µs. The supported CRC generation claim in `radio-121` applies to the polynomial reading only. The worked example gives a different bit order. See the [calculations](standards.md).

The changes affect fixtures, checkers, test configuration and documentation. Production protocol behavior is unchanged.

## Independent assessment

| Suite | Files | Claims | Supported | Regression | Weak | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| CAN and diagnostics | 43 | 209 | 74 | 112 | 23 | 0 |
| FlexRay | 82 | 195 | 86 | 105 | 4 | 0 |
| Transport, LIN and other modules | 14 | 75 | 31 | 41 | 1 | 2 |
| Wi-Fi, ITS and GeoNetworking | 28 | 149 | 75 | 62 | 9 | 3 |
| SUMO | 27 | 95 | 9 | 85 | 1 | 0 |
| Python | 28 | 185 | 14 | 166 | 5 | 0 |
| **Total** | 222 | 908 | 289 | 571 | 43 | 5 |

A supported claim checks a specific provision in the selected case. A regression checks a RODAS behavior. A weak check can accept a violation of the claim. An unresolved claim lacks sufficient authority for a decision. A resolved finding may establish only a model regression. Compare the original and revised claim before treating it as evidence of conformance.

### Where a passing run can still mislead

* **CAN arbitration** — In `can-016` the extended frame wins with the smaller base prefix and the loser reports the expected bit time. A comparator that calculates the delay could give exactly that result. The observation establishes the winner and timing.
* **Radio reception** — In `radio-N01` a receiver that ignores a bad CRC could still pass every valid transmission. Corrupt the same bit in both copies and require a format error with no payload.
* **Vehicle response** — In `python-024` the second command could apply and release on schedule without slowing the vehicle again. Measure speed through each command and recovery window.
* **FlexRay and SUMO** — In `flexray-022` accepting a replay in place of the first frame preserves both counts. In `sumo-005` two contradictory labels could pass substring checks. Check order in the first case and the complete row in the second.

## Execution evidence

The [extended framework](../../README.md#extended-framework) used INET base `413f502e0d` with staged tree `279218fd8869d80c66b37e5c1d9b6b886dfa0930`, OMNeT++ 6.5.0 and SUMO 1.25.0. The [stock INET results](../../plan/pending/automotive-test-corrections.md) predate these corrections.

| Check | Result |
| --- | --- |
| Native fixtures | 194 per mode, zero skips. Each mode verified 256 positive protocol verdicts and the expected invalid DENM coordinates diagnostic. Debug-only assertions do not run in release. |
| Python | 52 unit tests in 11 files and 33 invocations of 17 scenario scripts. The repetition script selects release. The intersection runs used TraCI. The follow-up included OSG and QuadTree. |
| Platform | 50 configurations per mode. The summaries matched byte for byte. All 1,020 scalar and 787 vector rows matched by configuration. Only timestamp, process and path metadata differed. |
| Visualization and smoke | Both modes matched 45, 45 and 38 observations for Domain, DomainOutage and DomainCutSingle respectively. Smoke checks passed in both builds. |

The 432 entries in the execution record count each native fixture and scenario invocation by mode and each unit test file once. They use the last run of each revised fixture, including the two amended CAN files and both platform campaigns. Smoke checks and intentional failures are separate.

### Reproduce the negative controls

Build both modes and their protocol libraries using the [test guide](../../tests/README.md). From the repository root with the simulation environment active, run the following commands.

```sh
python3 audit/automotive-seventh-review/can_controls.py
python3 audit/automotive-seventh-review/flex_sumo_controls.py
python3 audit/automotive-seventh-review/transport_radio_controls.py
python3 audit/automotive-seventh-review/python_controls.py
python3 audit/automotive-sixth-review/probes.py
```

All 66 new release controls detected the intended changes. They cover 38 CAN findings, 17 FlexRay and SUMO findings, and 11 transport, runner and radio findings. For example, `mixed-028` removes the second prepared run and its verdict from an otherwise successful report. The runner must reject the truncated selection. An additional boundary probe moved the valid XL control from 435 to 419.5 ms, adjusting both expected times. The independent 430 ms exclusion guard rejected the receipt at 419.5734 ms. The 11 Python control methods cover 23 findings including optimization. All seven earlier probes also produced their expected diagnostics. A control demonstrates sensitivity to the specified change. It cannot exclude other ways a violation could pass.

## Review boundary

Fresh reviewers received the claim IDs, file paths and wording from review six without its verdicts, run results, production source or change descriptions. They traced the frozen fixtures, configuration and test helpers against available primary references. Review started at `a764989`. Later snapshots included the visualized platform correction at `fcf02fd`, CAN tests at `0bef4c1` and radio inputs at `924d30e`. Separate fresh reviews superseded earlier assessments of the counter fixture at `ba4b49d`, the fault-injection fixture at `f4d0c15` and OCB contention at `9ffb601`. The [559 input hashes](inputs.sha256) include 30 INET protocol helpers under `protocol-lib/`. The standards texts are outside the archive.
