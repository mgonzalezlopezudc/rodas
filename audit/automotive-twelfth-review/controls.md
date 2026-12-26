# What can pass when an observation is missing?

All results in this note were reproduced in both debug and release unless the row names a mode. The normal fixtures remained unchanged. The controls deliberately alter a stimulus, a test observer or a selection in an isolated copy. An accepted alteration demonstrates a limit of the check. It does not show that the simulator exhibited the altered behavior during a normal run.

## Run selection and completion

| Probe | Change | Observed result and interpretation |
| --- | --- | --- |
| Default selection | Leave [SumoSpeedControl](../../tests/misc/sumo/SumoSpeedControl.test) at `-r 0..13`. Insert a final `-r 0` in the arguments passed to Cmdenv by the test tool. | PASS with only header 0. With explicit `tests/run-test --runs 0..13` and the same final override, the runner rejects the selection. |
| Per-run evidence | Return immediately from `finish()` for `testCase == ARBITRATION` only. Those are runs 12 and 13, one per backend. | The full file passes, losing the check for the sequence 14, 7, 9, 12, release. Run 13 in isolation fails the stdout match. Header counting alone cannot prevent this. |
| Program identity | Reverse the comparison of the active run number with 1 in [FlexRayTtdLifecycle](../../tests/protocol/flexray/FlexRayTtdLifecycle.test#L46). | PASS with two verified runs. Both programs still execute, but the harness accepts their names in either order. This matters when assigning results to a run number. |
| Concurrent window | Run the existing [controller guard probe](../automotive-guard-followup/controls.py). | The harness rejects 100 and 2,999 µs with the unfinished-window diagnostic and accepts 3,000 and 3,001 µs. |
| Ordered windows | In [Iso11898ArbitrationNoAck](../../tests/protocol/can/Iso11898ArbitrationNoAck.test#L32) replace the 50 ms limit with 9,999 µs, then 10,001 µs. | The first fails for an outstanding concurrent window. The second passes. Two consecutive 20 ms exclusions cannot both finish in 10.001 ms. The two registered claims concern ACK behavior and error counters through the earlier observation period. This is a separate harness limitation. |

The default selection problem is in [tests/run-test](../../tests/run-test#L163). Lines 36–43 parse the range, but lines 164–165 enter validation only for an expected protocol verdict or an explicit command-line selection. The [range replay](ranges.csv) records the positive control for all 24 affected files. Every unmodified run had its expected header, matching finish, run identity and one relevant completion marker. Across both modes, 210 runs reached their time limit, 14 exhausted the event queue and 10 ended explicitly. The last two outcomes belong to the OSG and filtered-exchange probes.

For ordered exclusions the [RODAS finish override](../../tests/protocol/support/RodasProtocolTester.cc#L12) checks pending concurrent timers. In the pinned extended INET test helper, `ProtocolTester.cc` lines 267–305 accept an unviolated ordered `Never` at finish and can advance past a second such step that never started. A regression control should distinguish a timed exclusion from a deliberately untimed watch until simulation end.

## Does the observation actually run?

| Fixture | Independent alteration | Outcome |
| --- | --- | --- |
| [AutomotiveEventChainCanvasVisualizer_1](../../tests/misc/sumo/AutomotiveEventChainCanvasVisualizer_1.test#L39) | End at 1 ms instead of 820 ms. First sample is at 800 ms. | PASS. The unconditional finish message survives without a single display check. |
| [PacketExchangeCanvasVisualizer_1](../../tests/module/PacketExchangeCanvasVisualizer_1.test#L69) | End at 1 ms instead of 1.15 s. First sample is at 700 ms. | PASS. No before, accepted or repeated sample is required to print the marker. |
| [FlexRayApplicationMessageIdentity_1](../../tests/module/FlexRayApplicationMessageIdentity_1.test#L130) | Omit only the 91 ms overflow trigger. | PASS without attempting the overflow check. |
| [FlexRayLatestValueReception_1](../../tests/module/FlexRayLatestValueReception_1.test#L87) | Separately omit the 395 ms synthetic decisions or the 396 ms policy configuration trigger. | Both pass. Live traffic checks can succeed while the synthetic branch is absent. |
| [SumoDynamicHost](../../tests/misc/sumo/SumoDynamicHost.test#L152) | Move the send delay from 99.95 ms to 1 s, beyond the 310 ms horizon. | Debug fails at 200 ms on missing send and reception start. Release prints success. Its critical comparisons use `ASSERT`, as the register already qualifies. |
| [SumoItsG5](../../tests/misc/sumo/SumoItsG5.test#L216) | Ignore roadside CAM reception callbacks before the leaving vehicle disappears. | PASS. A post-removal event suffices in debug. The test does not require roadside receipt on both sides of removal. This control does not count how many earlier callbacks occurred. |
| [VamCodec_1](../../tests/unit/VamCodec_1.test#L76) | Change the expected asymmetric area offset from 9 to 8. | Debug fails its assertion. Release raises the prediction-fields error. A first debug attempt found an old library missing the VAM encoder. Only the rerun after rebuilding counted. |

## Does the test distinguish the proposed explanation?

| Probe | Result |
| --- | --- |
| [FlexRay channel selection](../../tests/protocol/flexray/FlexRayTtdStartupChannelSelection.test#L25) | Exchanging both PHY paths, channel arguments, expected and forbidden grid values passes with A leading by 1 µs. This counters the hypothesis that the model always prefers B. The registered fixture exercises B first only. |
| [LIN sporadic priority](../../tests/protocol/lin/LinSchedules.test#L122) | Changing only members `1 2` to `2 1` fails at the 18 ms header with 0x42 instead of 0xC1. Swapping the two expected protected identifiers and their complete response bytes at 18 and 38 ms then passes both runs. Updates, IDs and arrival order were unchanged. |
| [Global congestion](../../tests/protocol/itsg5/GeoNetworkingDccNet.test#L78), run 1 | In a diagnostic copy, stop at the low report comparison and print the captured last high timestamp and current timestamp. Both builds give 254.88135023 and 354.88135023 ms. The 200 ms input change precedes the second high report. An alternative explanation based on simultaneous events does not apply to this seed. |
| [CAM feedback](../../tests/protocol/itsg5/CamCongestionFeedback.test#L70), run 0 | Changing the last global report from 1.0 to 0.0 fails step 17 on the final generation interval. The test is sensitive to that report despite the previous unavailable local sample. Only the first two CAMs are correlated through reception. |
| [SPATEM](../../tests/protocol/itsg5/SpatemDissemination.test#L69), run 0 | Replacing the explicit 36001 input with 36000 passes. Both values are checked for absence of a finite end. This does not distinguish preservation of the two encoded meanings. |
| [Traffic awareness](../../examples/automotive/awareness/check.py#L33), Queue | In the first captured warning, flip bit 65 of the DENM payload, counting from zero, most significant bit first. The parsed warnings and full scenario comparisons remain unchanged. Also flipping bit 97 changes sequence 0 to 128 and is rejected. This tests the capture reader, which checks the header station but skips the originating station inside ActionID. It does not replay a modified frame over the radio. |

## Reproducing the probes

Use the [extended environment](../../tests/README.md#native-fixtures) at the revision and dependency versions in the [report](README.md). Place each disposable fixture in the original suite directory to preserve relative includes. Give it a unique basename. Where a C++ namespace is named for the fixture, update that namespace to match. Run `MODE=debug tests/run-test PATH` and repeat in release. For a selected case insert `--runs N` before the path. Remove the disposable files before validating the inventory.

For the range control, a temporary wrapper around `opp_test` can forward generation unchanged and append `-r 0` just before the `-- FILE` separator of the run command. Copy the work directory's `test.out` before returning, preserving the real exit status. For an ordinary replay omit the override. Split stdout at each configuration header and compare the selected numbers in order, the run IDs, termination, finish records and per-run markers. [The recorded replay](ranges.csv) hashes the exact text from each header to the next header or end of stdout. New run IDs will change these digests.

The existing [byte controls](../automotive-standards-followup/controls.py) challenge the two single-hop congestion words, ISO-TP targets and short and final-frame filler checks. Reproduce them with `python3 audit/automotive-standards-followup/controls.py`. They require a failed assertion at the intended observation point.
