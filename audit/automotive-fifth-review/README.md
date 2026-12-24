# Fifth independent review of RODAS tests

The most useful next change is to separate **how many events occurred** from **what the first event contained**. The FlexRay control below shows how a passing fixture can overlook a duplicate. Two CAN fixtures also omit a stimulus needed for their stated claims. These findings concern what the tests establish. They do not demonstrate defects in the simulated protocols.

## Results

**The review found 69 open groups in 53 of the 222 files.** Of the 647 groups, 203 support the cited requirements and 375 check the specified behavior of the model.

[Assessments](assessments.csv) lists every reviewed group, its source lines, the requirement or modeled behavior, and the evidence. Filter the `verdict` column to investigate the open groups. [Execution results](runs.csv) records the separate simulation and Python outcomes. [Input hashes](inputs.sha256) identify the exact sources and fixtures.

| Selection | Files | Groups | Supported | Regression | Weak | Faulty regression | Invalid | Unresolved | Files with open findings |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CAN and diagnostics | 43 | 115 | 59 | 45 | 6 | 3 | 2 | 0 | 10 |
| FlexRay | 82 | 162 | 68 | 86 | 8 | 0 | 0 | 0 | 8 |
| Wi-Fi, ITS and GeoNetworking | 28 | 99 | 45 | 44 | 7 | 1 | 0 | 2 | 9 |
| SUMO | 27 | 71 | 4 | 61 | 6 | 0 | 0 | 0 | 6 |
| ISO-TP, LIN, SOME/IP and other modules | 14 | 58 | 15 | 28 | 1 | 7 | 0 | 7 | 7 |
| Python | 28 | 142 | 12 | 111 | 15 | 0 | 4 | 0 | 13 |
| **Total** | **222** | **647** | **203** | **375** | **43** | **11** | **6** | **9** | **53** |

No group received the wrong-expectation verdict. The 69 open groups include 60 gaps in the test evidence or setup and nine unresolved standards questions. Three invalid groups belong to a single historical migration test.

Reviewers grouped related assertions within each file. A file can contain supported and open claims. Group boundaries differ from those of the [fourth review](../../plan/pending/automotive-test-corrections.md#fourth-review-at-0a6832b2fe), so the difference in totals cannot be interpreted as a correction rate.

* **Supported** means the observed behavior supports the specified requirement in the tested case. **Regression** identifies a valid check of model behavior, including a particular choice among permitted alternatives.
* **Weak** means an execution violating the claim can still pass. **Invalid** means the setup does not exercise the claim. **Wrong** identifies a conflict with a requirement.
* **Faulty regression** identifies a gap or error in a check of the model's own behavior. **Unresolved** means the available authority does not settle the expected result.

## Three controls that distinguish a pass from evidence

After the static assessments, the following experiments used temporary copies under the same test directories. All original inputs remained intact. To reproduce the experiments, build both modes of the [extended framework](../../README.md#extended-framework), its protocol test library and RODAS, then run `python3 audit/automotive-fifth-review/probes.py` from the repository root. The script requires the specific expected failures as well as the positive controls.

### A duplicate notification can satisfy a count of one

[FlexRayBufferOutcomes](../../tests/protocol/flexray/FlexRayBufferOutcomes.test#L52-L53) combines `exactlyTimes(1, …)` with an assertion about a null frame in slot 2. In the INET test helper, `ProtocolTester.cc` lines 560–586 select occurrence one when a pattern has assertions and no explicit position. Lines 819–840 increment the guard count only for matching occurrences. The second notification therefore never increments that count.

In debug, a temporary listener repeated the first PHY reception notification inside the same 80 µs window. A separate count of two without a payload assertion passed alongside the original count of one. Changing that separate count to one failed with two observed events. The control repeated a notification only. It says nothing about whether a second frame was transmitted.

Keep the assertion and pair it with an independent count over the same source, signal, filters and time window. [Dynamic frame validation](../../tests/protocol/flexray/FlexRayDynamicFrameValidation.test#L16-L18) already uses this pattern. The same issue merits attention in [digital bit corruption](../../tests/protocol/flexray/FlexRayDigitalBitCorruption.test#L60-L68) and [late integration](../../tests/protocol/flexray/FlexRayTtdLateIntegration.test#L22-L27). A search for assertions inside counts alone would also flag fixtures that have an independent count.

### A length code of 12 does not exercise a 12-byte payload

[Iso11898CanFdDlcAndEsi](../../tests/protocol/can/Iso11898CanFdDlcAndEsi.test#L32-L43) checks a 24-byte payload with data length code (DLC) 12 and a 48-byte payload with DLC 14. The description includes 12 bytes. The [traffic configuration](../../tests/protocol/can/Iso11898CanFdDlcAndEsi.test#L77-L96) omits this length.

In debug, explicitly forbidding a 12-byte lower-layer submission from ECU B for 10 ms still passed. Replacing the 24-byte stimulus with 12 bytes triggered that prohibition at 1.226 ms. Removing the prohibition and requiring DLC 9 passed. Add a separate case for 12 bytes and keep the existing 24- and 48-byte checks.

### A release success marker can survive a wrong field value

[GeoNetworkingIntrospection](../../tests/unit/GeoNetworkingIntrospection_1.test#L116-L144) constructs two geographic broadcast packets with an angle of 45 degrees. A temporary copy expected 46 degrees. Debug rejected the altered expectation. Release printed the success marker and passed because the angle comparison is inside `ASSERT`. Other checks in that fixture remain active. Keep debug assertions and use an explicit comparison for any field or formatted value that release is intended to verify.

## Other priorities

1. **Trigger the claimed CAN retry.** [Suspend and exceptions](../../tests/protocol/can/Iso11898SuspendAndExceptions.test#L93-L135) checks the error state indicator on transmission. The later error affects another sender and identifier. Force a retry of the original frame and verify the indicator on both attempts and at the receiver.
2. **Check identity at each hop.** [ITS-G5 end to end](../../tests/protocol/itsg5/ItsG5EndToEnd.test#L35-L54) pools radio observations across senders. A duplicate on one hop can compensate for an omission on another. Count each transmitter and frame separately. For [ISO-TP reassembly](../../tests/protocol/isotp/Iso15765SingleAndMultiFrame.test#L63-L78), vary the bytes by segment so a swapped payload cannot pass.
3. **Observe both sides of timing boundaries.** In [the application analysis fixture](../../showcases/flexray/tests/test_application_analysis.py#L178-L215), generation occurs before the observation window and acceptance occurs exactly at its start. Include acceptance strictly before the start as a separate case. In [DCC airtime](../../tests/protocol/wifi/itsg5/ItsG5DccAirtime.test#L135-L149), derive the forbidden interval from the observed transmission, then check the first eligible instant.
4. **Separate renderer output from delivery.** [The actuator panel](../../tests/misc/sumo/AutomotiveEventChainCanvasVisualizer_2.test#L26-L50) is a useful display check. Verify the actuator and monitor directly when claiming the command reached only one endpoint.

## Standards questions left open

Seven groups require the full clauses of [ISO 15765-2:2024](https://www.iso.org/standard/84211.html) for ISO-TP framing, flow control and timing. The available ISO description identifies the edition and scope. The local Linux documentation cannot establish all of the normative requirements. Two further questions arise from the available texts.

* [Profile 2 format selection](../../tests/protocol/wifi/itsg5/ItsG5Profile2Formats.test#L111-L130) records an ACK duration of 2 µs in run 10. The relationship between IEEE 802.11-2024 clauses 9.2.5.6, 9.2.5.7 and 31.2.1 leaves the exception unclear. Preserve the observed value as a model choice pending clarification.
* [Oriented GeoBroadcast](../../tests/protocol/itsg5/GeoNetworkingOrientedGbc.test#L62-L76) keeps distance b distinct from distance a. ETSI TS 103 836-4-1 V2.2.1 Tables 14 and 38 distinguish the fields, while Table 36 refers to distance a for both. The test can detect a swapped or copied field independently of the conflicting wording.

## Scope and reproducibility

Six reviewers started in separate fresh contexts with disjoint file lists. They examined test inputs, helpers, configurations and available primary sources without using production code, prior verdicts or simulation outcomes. The coordinator checked coverage, source identity and selected counterexamples. The review covers claims in the selected tests. It does not certify complete coverage of the underlying standards.

The selection covers 194 native fixtures and 28 Python files. The shared INET radiotap fixture stayed outside RODAS. The feature migration test is included for static assessment and requires the integrated project's feature registry for execution. The manifest uses paths relative to RODAS except for `protocol-lib/`, which denotes `$INET_ROOT/tests/protocol/lib/`. Tests were frozen from the working tree based on `04e9647edb3c5c10042dcf7f7658718593b8f9bf`, including local changes. The manifest identifies those contents independently of the base commit.

## Execution evidence

The [extended framework](../../plan/pending/automotive-test-corrections.md#rodas-with-the-extended-framework) used INET tree `279218fd8869d80c66b37e5c1d9b6b886dfa0930`, OMNeT++ 6.5.0 and SUMO 1.25.0 with OSG enabled in INET. The framework build reused compatible compiled objects as described in the linked record.

Both debug and release passed all 194 native fixtures with zero skips. Each mode produced 249 positive protocol verdicts and the expected diagnostic for invalid DENM coordinates. The result for each fixture uses its last complete attempt with the full run selection. Interrupted jobs were resumed by fixture. The remaining 174 debug fixtures completed the earlier selection of 20. Release results include reruns of affected fixtures after the OCB test network change.

All 49 Python unit tests in ten files passed. Of the 17 scenario scripts, 16 passed in both modes. The platform repetition script explicitly selects release and passed in that mode. The gateway results check used General, Outage and TimeAware. The SUMO follow-up included OSG and compared the traces with and without the QuadTree cache on TraCI and embedded SUMO. The historical migration test was the only file assessed without execution.

The vehicle platform comparison ran all 50 configurations independently in each mode. The two summary files were byte-for-byte identical. Matching the exported observations by configuration name yielded the same 1,020 scalars and 787 vectors, including their sample times and values. The exports differed in row order, run identifiers, timestamps of execution, process IDs and paths. These observations cover the exported measurements only.

Each executed row in [runs.csv](runs.csv) includes the SHA-256 digest of its log. In the downloadable archive, the corresponding log is under `logs/<mode>/<file>.log`, preserving the relative source path. The archive also contains the reviewed inputs, control output and platform comparison files. To reproduce the simulations, use the [test instructions](../../tests/README.md) in the full checkout.
