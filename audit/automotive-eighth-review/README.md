# Eighth independent review of RODAS tests

**All 194 native fixtures passed in debug and release on extended INET.** Of the 48 [previous findings](../automotive-seventh-review/README.md), **34 were resolved**, 9 were partially addressed and 5 reference questions remain open. Reviewers identified 33 additional gaps. **47 claims across 34 files remain open.**

The [finding register](findings.csv) pairs each original claim with the current assessment, change, control and next check. Use the [full assessment](assessments.csv) for the reasoning and source lines behind each verdict. The [run record](runs.csv) gives each final log's SHA-256 digest.

## Two framework findings

* **Retry timing** — Extended INET's 10 MHz receive-start delay agrees with the 2012 table. The 2016, 2020 and 2024 editions shorten it by 9 µs. A [separate proposed INET patch](inet-ofdm.patch) moved the retry draw from 350 µs to 341 µs after DATA start in all four access categories. Each library rejected the other timing. Keep the existing expectation with the original library.
* **NGV padding** — One transmission reaches the correct airtime with a 467-byte PSDU and 44 PHY pad bits. The IEEE calculation gives 472 bytes and four pad bits. The new comparison checks both quantities independently. It preserves the model result for regression testing. The independent reviewer classified that expectation as wrong for the standards claim (`radio-N02`). The [separate IEEE probe](ngv_padding.py) tests the required split directly. It passed runs 0, 2 and 4 and failed runs 1, 3 and 5.

The [reference notes](standards.md) give the clauses, affected configurations, comparison procedure and the limits of both findings. Neither change was applied to the production framework used for the campaigns.

## What changed in the fixtures

* **CAN arbitration and faults** — The new [observer](../../tests/protocol/can/CanPhaseObserver.h) compares submitted bit streams and inspects detector lists, active transmitters and scheduled dominant intervals. The model resolves these centrally. Seeing the expected detector and timing does not demonstrate a separate error calculation at each controller. Recovery now counts every ACK contribution, including contributions from unexpected ports. The [confirmation checks](../../tests/protocol/can/CanConfirmation.h) follow packet trees through delivery outcomes.
* **CAN suspension** — At 2 µs per nominal bit, active starts are 222 µs apart. The passive transmitter adds eight bits for 238 µs. A peer starts during suspension. The three extra successful receptions lower B's receive error counter from 15 to 12 before the synthetic exception. The two expected outcomes in `can-158` are now 20 and 13.
* **CAN bit errors** — [Fault injection](../../tests/protocol/can/Iso11898FaultInjection.test) calls the PHY's fault decision for three bit counts at three data error rates, with the nominal rate set to zero. Each cell has 10,000 trials per seed for seeds 17 and 29. The acceptance band is six binomial standard deviations around the expected number of faults, with zero required at zero rate. This checks the probability calculation separately from the end-to-end delivery counts. Additional paired links isolate the preface CRC and final end-of-frame bit.
* **FlexRay** — Each injected sequence must produce one ordered decision, including both obsolete inputs around a malformed one. A valid header on channel B must interrupt listening before truncation. Header checks allow for the propagation delay on each channel and all 64 bits through the following byte start sequence. WireJunction copies the signal and assigns a new transmission ID per branch. The wire probes follow the original tree, then match the branch ID, update order and exact timestamps.
* **LIN and SUMO** — The LIN master counts missing and invalid responses separately, including zero counts. The SUMO panel checks each complete label before the timestamp so contradictory text cannot pass.
* **Radio** — The tests exercise older position samples, invalid congestion feedback, deferred CAM position and identity, DENM geometry and cancellation counts. They observe eligibility before contention and require final discard at the ninth ACK timeout. The NGV test requires rejection of the corrupted transmission followed by delivery of a valid one.
* **Python** — The checks now follow each braking and recovery window, match received CAMs to rejection conditions, identify the surviving actuator path, order warning cancellation and correlate applied speed with pending advice. Simultaneous healthy copies still cannot show which copy triggered actuation.

## Independent assessment

| Suite | Files | Claims | Supported | Regression | Weak | Wrong | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CAN and diagnostics | 43 | 212 | 60 | 137 | 15 | 0 | 0 |
| FlexRay | 82 | 195 | 82 | 110 | 3 | 0 | 0 |
| Transport, LIN and other modules | 14 | 76 | 27 | 45 | 2 | 0 | 2 |
| Wi-Fi, ITS and GeoNetworking | 28 | 150 | 75 | 67 | 3 | 1 | 4 |
| SUMO | 27 | 95 | 9 | 84 | 2 | 0 | 0 |
| Python | 28 | 185 | 16 | 154 | 15 | 0 | 0 |
| **Total** | 222 | 913 | 269 | 597 | 40 | 1 | 6 |

A supported claim checks a particular requirement in the selected case. A regression checks model behavior. A weak check can accept a violation of the claim. A wrong expectation conflicts with the cited provision. An unresolved claim lacks sufficient authority for a decision. A resolved finding may establish only a model regression. Compare the original claim with the revised scope before drawing a conformance conclusion.

### Examples of remaining limits

* **Event correlation** — In `python-073` the checker matches submitted trees to radio events. A single event containing several clones could count more than once. Require distinct transmit event IDs and disjoint intervals.
* **Control traffic** — In `python-057` a release with the wrong foreground payload could escape a filter that only selects correct payloads. Count all foreground releases before checking their contents.

## Execution

The [extended framework](../../README.md#extended-framework) used INET base `413f502e0d`, staged tree `279218fd8869d80c66b37e5c1d9b6b886dfa0930`, OMNeT++ 6.5.0 and SUMO 1.25.0. The campaigns used the extended release and debug libraries. The [stock results](../../plan/pending/automotive-test-corrections.md) predate these changes.

| Check | Result |
| --- | --- |
| Native fixtures | 194 per mode with zero skips, 258 positive protocol verdicts and the expected invalid DENM coordinates diagnostic per mode. Release covers only comparisons active in that build. |
| Python | 66 unit tests in 13 files, including 12 runner and environment tests. All 17 scenario scripts passed in 33 invocations. The repetition script selects release. The intersection runs used TraCI. The follow-up included OSG and QuadTree. |
| Platform | 50 configurations per mode. The summaries matched byte for byte. All 1,020 scalar and 787 vector rows matched by configuration. Only timestamp, process and path metadata differed. |
| Visualization | Both modes matched 45, 45 and 38 observations for Domain, DomainOutage and DomainCutSingle respectively. |
| Smoke | Both builds passed. |

The 434 entries count 388 native invocations, 13 Python unit files and 33 scenario invocations. Revised fixtures use their last verified runs. The smoke checks, intentional failures and separate INET comparison are additional evidence.

### Reproduce the controls

Follow the [test guide](../../tests/README.md) to build the extended framework and protocol libraries. With the environment active in the repository root, run the following commands.

```sh
python3 audit/automotive-eighth-review/can_controls.py
python3 audit/automotive-eighth-review/fixture_controls.py
python3 audit/automotive-eighth-review/radio_controls.py
python3 audit/automotive-eighth-review/python_controls.py -v
python3 audit/automotive-sixth-review/probes.py
```

All 43 earlier weak checks have controls. The 38 release controls cover 23 CAN, nine radio, four FlexRay, one LIN and one SUMO finding. Five Python control methods cover the other five findings. Seven earlier probes also produced the expected diagnostics. Each control shows sensitivity to the specified change only.

Six further release controls exercise issues found during this review.

* **CAN recovery** — Three controls cover the two bus-off fixtures. Before the correction, both recovery fixtures accepted an extra ACK from A because the selector treated an exception as a nonmatch. The new guards rejected that same injection. In the saturated case every frame must have its own ACK, and the final recovery group must occur 34 + 127 × 222 = 28,228 µs after restart.
* **FlexRay timing** — Both timing checks rejected observations 25 ns before the final required bit began.
* **Profile 2** — Two more controls remove the recorded data starts in profile 2 run 5 and retain only one in run 6. The observer now rejects each short list before indexing or erasing an element.

## Review boundary

Independent reviewers received claim IDs, file paths and claim wording, without earlier verdicts, run results, production source or descriptions of changes. They examined frozen tests, configuration and test helpers against available primary references. Reviewers could see the test probes that expose protected simulation state. This is a static assessment of the tests. The framework investigation above used implementation source separately.

The Python and SUMO review started at `50b34d1`, FlexRay and mixed protocols at `a77da30`, and CAN and radio at `084277b`. Separate independent passes on four recovery and header fixtures at `f2d31d4`, the final saturated recovery fixture at `c805ffa` and the profile 2 format fixture at `2c4836e` supersede the earlier assessments. The [input hashes](inputs.sha256) cover 565 files including 30 INET protocol helpers. The review preserves the 908 prior IDs. The two runner unit files are execution evidence outside the 222-file claim inventory. Standards texts are excluded from the archive.
