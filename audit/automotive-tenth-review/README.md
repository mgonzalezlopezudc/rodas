# Tenth independent review of RODAS tests

**24 findings remain across 22 files.** The review covers 927 claims in 224 files. Of the 16 earlier findings, four gained direct coverage, six CAN checks improved but still leave part of the claim open, and six standards questions remain. There are 12 additional findings, including the unresolved bit order of an NGV signaling CRC.

The register shows five resolved IDs and 13 new findings because the one-hour SPATEM boundary now has two rows. `radio-084` covers the model convention. `radio-NV01` keeps the standards question open. The four newly covered behaviors are secondary sampling, multicast discovery, DENM deletion and reporting a bad NGV CRC through the occupied interval.

[Claim assessments](assessments.csv) · [Finding register](findings.csv) · [Run record](runs.csv) · [Standards evidence](standards.md) · [Performance measurements](baseline.json)

## Scope and verdicts

Independent reviewers worked in fresh contexts from the test sources, their helpers and primary references. They received the 915 claim IDs from [review nine](../automotive-ninth-review/README.md) with the claim text, plus two new Python checks. They could add claims. They had no simulator implementation source, run results, change descriptions or earlier verdicts. The [frozen inputs](inputs.sha256) match the final sources at `83e95af`. The Python and SUMO reviewer started at `daf05df`. A separate reviewer assessed the revised performance test after its first review exposed shared mutable inputs. Another fresh reviewer checked all 15 discovery claims after the RPC monitor changed.

| Area | Files | Claims | Supported | Regression | Weak | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| CAN | 43 | 216 | 83 | 124 | 9 | 0 |
| FlexRay | 82 | 197 | 89 | 105 | 3 | 0 |
| LIN, ISO-TP, SOME/IP and other fixtures | 14 | 81 | 35 | 42 | 2 | 2 |
| Wireless and ITS | 28 | 151 | 83 | 62 | 1 | 5 |
| SUMO | 27 | 95 | 9 | 86 | 0 | 0 |
| Python | 30 | 187 | 12 | 173 | 2 | 0 |
| Total | 224 | 927 | 311 | 592 | 17 | 7 |

A supported verdict covers a specific provision in the tested case. A regression checks a model choice or a narrower behavior. A weak check can pass with the stated behavior missing. Unresolved means the available references cannot settle the expectation. A release pass covers only comparisons active in that build. The register keeps the earlier wording so a change of scope remains visible.

## What changed

* **CAN controllers.** [Opt-in monitoring](../../tests/protocol/can/can-controller-monitoring.md) lets the physical layer on each port compare levels and request active error flags. The default stays off. Arbitration evaluates the stuffed prefix at bid resolution. Timing violations compare configured rates or propagation limits. The bus schedules preface CRC and secondary sampling from predicted times. These observations cannot establish electrical pin timing.
* **CAN XL error rates.** Two seeds each exercise eight links with 160 one-shot frames per link. The four payload lengths cross two data bit error rates. The fixture checks the fault count within four binomial standard deviations and requires the clean packet trees to equal the delivered trees. The finite sample cannot prove the probability law for arbitrary inputs.
* **SOME/IP.** [Discovery runs 5–8](../../tests/protocol/someip/discovery.md) add IPv4 multicast, cancellation, refresh and delayed unicast responses. A client with a 10 ms start delay and 100 ms base interval sends Finds at 10, 110 and 310 ms without a matching Offer. A matching Offer cancels further Finds. The directed cases still run. Subscriptions, StopOffer, session wrap and provider failover lie outside this evidence.
* **DENM.** The [receiver probe](../../tests/protocol/itsg5/denm-dissemination.md) finds the live action at 1.059 s and checks its absence during the expiry notification at 1.060 s. Deletion is a permitted option.
* **NGV.** The [extended INET patch](../../_scripts/inet-wireless.patch) reports a signaling CRC failure at packet reception end. The [test](../../tests/protocol/wifi/itsg5/ngv-ppdu.md) checks busy time against the legacy SIGNAL duration, the affected packet tree and the absence of that reason on a valid-CRC mode mismatch. It measures packet-level carrier sense.
* **Performance reports.** The [unit test](../../tests/runner/test_performance.py) now changes the debug workload without changing release inputs. The release comparison must still show a 50% reduction. Previously the same Python object represented both modes.

## Remaining work

1. **CAN controller decisions.** The static review keeps five claims open about the cause of the observations. A bus could compute a result centrally and reproduce the expected local signals. The separate decision experiments below address this risk for the current implementation. The general error probability claim also remains broader than the measured points.
2. **CAN and FlexRay outcomes.** Check both CAN XL co-winner outcomes by packet tree, receiver behavior during suspension and ACK contributions on malformed XL frames. Check FlexRay null-frame fields and count host deliveries from the start of each exchange.
3. **Wireless and CAM observations.** Count all OCB retry-limit and discard indications through the final ACK timeout. Exercise a cooperative awareness message (CAM) with an independently timestamped position fix older than the generation time in the connected and merge scenarios. A generation timestamp substituted for the fix time can pass today's checks.
4. **Directed discovery.** Tie each later timeout to the corresponding request and provider receipt. Reject extra Finds throughout the period of availability. The multicast scenarios already count both sends and receipts.
5. **Standards.** The [seven reference questions](standards.md) concern ISO-TP address placement and padding, two GeoNetworking inconsistencies, the one-hour SPATEM boundary, NGV ACK duration and NGV signaling CRC bit order. The model check for exactly one hour is recorded separately from the unresolved normative question.

## Execution

The local runs used OMNeT++ 6.5.0 and extended INET. The original RODAS commit `0d22bc3` used staged tree `a4d46928e6709f4dc2e30bd3272da237d7573dd4`. A fresh source preparation reproduced the revised tree `a89dc9f21ee31a6dc6c08a23764506a74545fb8c`. Both RODAS and INET need rebuilding. The stock framework has a different test selection.

The baseline passed 194 fixtures in each mode with 259 positive protocol verdicts and zero skips. The two-worker native runs took 1,221.11 s in debug and 430.71 s in release.


| Revised build | Result |
| --- | --- |
| Native fixtures | All 194 passed in each mode with zero skips, 264 positive protocol verdicts and the expected rejection of invalid DENM coordinates. The five additional verdicts cover four discovery cases and one NGV case. |
| Python | All 71 unit tests in 15 files passed. All 17 scenario scripts passed in 33 invocations. The repetition script uses release only. |
| Platform | Each mode exercised 50 cases. Summaries matched byte for byte. All 1,020 scalar and 787 vector records matched by configuration across both revised modes, the baseline release and both modes from review nine. |
| Smoke and integration | Both smoke checks passed. The SUMO follow-up checked OSG and QuadTree in both modes. The connected example measured 0.248334 ms from direct transmission start to rear DENM receipt in Detailed. |

The [436 entries](runs.csv) count 388 native invocations, 15 unit files and 33 scenario invocations. Two runner unit files are execution evidence outside the 224-file claim inventory. Smoke checks and negative controls are additional. Each mode used unchanged RODAS, INET and protocol test libraries during its recorded campaign.

### Export checks on the baseline recordings

The [export check](check_exports.py) copies the original recordings. It removes the cache receipts, verifies a fresh export, checks reuse, corrupts every CSV table and checks both repair and subsequent reuse. It removes the generated reports before each step. The replay tables and reports and the platform summary matched byte for byte. Fresh platform CSV exports can change row order. All 9,438 rows matched including multiplicity and ordered vector samples. A cache hit preserved the table bytes and file identity.

| Analysis | Fresh | Cached | Corrupted then repaired | Reused after repair |
| --- | ---: | ---: | ---: | ---: |
| 50 platform cases | 20.28 s | 5.85 s | 19.64 s | 5.65 s |
| Four replay cases | 1.70 s | 0.92 s | 2.08 s | 1.06 s |

These are single local observations on a shared machine with other jobs running. They include analysis and report generation. The [raw measurements](baseline.json) include build, smoke and native suite timings with two native workers per mode. The 4,000-command benchmark produced identical input and output digests before and after the changes. No timing threshold follows from this sample.

## Negative controls and reproduction

The [CAN](can_controls.py), [discovery](discovery_controls.py), [radio](radio_controls.py) and [performance](performance_control.py) controls rejected all 16 substitutions at the intended diagnostics. The [seven existing probes](../automotive-sixth-review/probes.py) also matched their expected outcomes. One discovery control injects a duplicate client receipt into the monitor. An independent reviewer checked that the test now requires all four request and reply events in order. The two remaining discovery findings concern directed traffic.

### Does the bus use the controller's decision?

A diagnostic emitted by a controller could simply repeat a bus decision. To distinguish these mechanisms, a [separate release build](controller_decisions.py) first ran each original fixture successfully, then suppressed a selected return value after the corresponding diagnostic. All eight changes reached the selected method and failed a downstream check.

| Suppressed decision | Observed failure |
| --- | --- |
| Arbitration loss | A second transmission by ECU A exceeded the allowed count. |
| Co-winner mismatch | ECU B no longer requested the active flag. |
| Active flag after collision | The 12 µs dominant interval was absent. |
| Propagation limit exceeded | ECU B received the prohibited frame. |
| Data-rate mismatch | ECU D received the prohibited frame. |
| Preface CRC mismatch | The receiver no longer reported the detector error type. |
| Active flag after nominal sampling | The slipped receiver's bus lacked the 12 µs dominant interval. |
| Secondary sample mismatch | The receiver accepted the frame in the bad-offset case. |

These experiments establish a causal dependency in this implementation. They leave the source-only verdicts intact. In particular, they cannot establish independent acquisition of each sample. In the preface CRC case, failure ended the run before the BER trials finished, producing a secondary count diagnostic. The expected detector failure occurred first.

Follow the [test guide](../../tests/README.md) to prepare the extended environment and both protocol libraries. From the repository root, with the environment active, run the following commands. The export checks take existing result directories from the platform and replay scripts.

```sh
review=audit/automotive-tenth-review
python3 "$review/can_controls.py" --jobs 2
python3 "$review/discovery_controls.py"
python3 "$review/radio_controls.py"
python3 "$review/performance_control.py"
python3 "$review/controller_decisions.py"
python3 audit/automotive-sixth-review/probes.py
RODAS_MODE=release python3 "$review/check_exports.py" platform out/baseline/platform
RODAS_MODE=release python3 "$review/check_exports.py" replay out/baseline/replay
```
