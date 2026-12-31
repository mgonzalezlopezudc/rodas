# RODAS test status and quality

[CAN](reports/black-box/99/README.md) checks extended identifiers, mixed formats and delayed arbitration samples. [FlexRay](reports/black-box/100/README.md) accepts both signed startup limits and rejects a deviation one tick beyond either limit. [TSN](reports/black-box/101/README.md) tracks two streams with overlapping sequence numbers through an Ethernet MAC. [PC5](reports/black-box/102/README.md) changes the receive map independently of transmit selection and exercises exceptional resources when sensing is unavailable.

[Local CAN arbitration](reports/black-box/94/README.md) now samples propagated bids and handles [ties and shutdown](reports/black-box/98/README.md). [FlexRay](reports/black-box/95/README.md) distinguishes one startup identity from two during passive recovery. [TSN](reports/black-box/96/README.md) checks R-tag decoding across sequence wrap and at timer expiry. [PC5](reports/black-box/97/README.md) applies encoded common and dedicated time maps and reuses a stored map across cells.

[CAN arbitration](reports/black-box/90/README.md) reverses receiver delivery order when distances swap, while the central decision stays fixed. [FlexRay](reports/black-box/91/README.md) combines oscillator changes with six cycles of complete channel loss. [TSN recovery](reports/black-box/92/README.md) checks sequence wrap and timer reloads after discards. [PC5](reports/black-box/93/README.md) now distinguishes target-carrier coverage from configuration supplied on another carrier.

[CAN FD feedback](reports/black-box/89/README.md) now reports the final CRC comparison and its reaction across the delimiter. [Passive-state tests](reports/black-box/84/README.md) check both error counters and the transmitted error state indicator. [FlexRay](reports/black-box/85/README.md) checks macrotick placement through channel loss. Ethernet checks cover [short PLCA opportunities](reports/black-box/86/README.md) and [late redundant frames](reports/black-box/87/README.md). [PC5](reports/black-box/88/README.md) retains the prior time pool during scripted acquisition.

[Review 83](reports/black-box/83/README.md) checks vector recovery at the forward window boundary and after a timeout. [Review 77](reports/black-box/77/README.md) identifies six unsupported Group C payloads across four ETSI message types.

[CAN FD frame validity](reports/black-box/82/README.md) now covers all 16 data length codes in both FD formats with BRS set. A dominant final EOF bit permits reception while preventing sender confirmation. Separate reviews cover [five arbitration boundaries](reports/black-box/78/README.md) and [secondary sample timing](reports/black-box/79/README.md). FlexRay checks cover [changing oscillator drift](reports/black-box/80/README.md) and [both rate limits](reports/black-box/81/README.md).

**[RODAS PLCA participants recover after invalid carrier and stop at opportunity 255](reports/black-box/76/README.md).** The edge example selects the new participant. The [CAN review](reports/black-box/74/README.md) checks extended-format arbitration and retry, and the [FlexRay review](reports/black-box/75/README.md) checks the positive rate limit under drift.

[Review 73](reports/black-box/73/README.md) verifies that the ACF decoder ignores 69 reserved bits in a mixed Classical CAN and CAN FD batch. The fixture passed in release and debug.

**[SOME/IP-TP reached Edge](reports/black-box/69/README.md) and [Classical CAN and CAN FD reached Survey](reports/black-box/70/README.md).** Thirteen more SOME/IP-TP assessments have bounded verification.
[FlexRay clock checks](reports/black-box/71/README.md) distinguish the order of rate calculations and follow recovery. [PLCA diagnostics](reports/black-box/72/README.md) reproduced transmission after unvalidated carrier and counting beyond opportunity ID 255 in extended INET.

**[SOME/IP-TP reached Core](reports/black-box/64/README.md) and [FlexRay TT-D reached Survey](reports/black-box/68/README.md).** That snapshot had 29 verified and 160 partial assessments across 228 rows.
[CAN arbitration](reports/black-box/65/README.md) and [PLCA recovery](reports/black-box/66/README.md) have new fixtures. The [ISO-TP replay](reports/black-box/67/README.md) leaves the source-dependent verdicts open.

**[Review 63](reports/black-box/63/README.md) raises the verified count to 26 of 228 assessments.** Three independently reviewed files cover SOME/IP-TP response limits, UDP matching and protected notifications at two clients.

**[Review 62](reports/black-box/62/README.md) checks PLCA status at the start of a coordinator beacon.** The fixture passed in both modes. The review also repeats the fourteen Review 61 native fixtures in debug.

**[Review 61](reports/black-box/61/README.md) adds six independently reviewed files covering fourteen model regressions.** They check PC5 and emergency replay, braking analysis, CAN and the SUMO backends.

**[Review 60](reports/black-box/60/README.md) raises the verified count to 20 of 228 assessments.** Four new fixtures cover CanTp addressing and padding, SOME/IP-TP segmentation, session changes and error responses. The [priority list](reports/black-box/60/priorities.csv) identifies 37 partial assessments that still have pinned sources and only regression evidence.

[Reviews 45–59](reports/black-box/59/README.md) linked 219 of 228 assessments to runs on that snapshot. All 232 native fixtures in that series passed in release and debug. The [SOME/IP-TP feature map](../doc/project/evidence/protocol/someip-tp/features.md) supported Survey at that revision. The [standards assessment](reports/conformance/README.md) distinguishes the seven unresolved test claims from open requirements across protocol roles. Use the [file inventory](#file-inventory) to find a test, then filter the [claim register](quality/claims.csv) by its repository path to see what the test observes, the source of each expectation and the limits of the evidence.

## Execution evidence

| Scope | Recorded result | What it covers |
| --- | --- | --- |
| [Reviews 74–76](reports/README.md), 31 December 2026 | All 13 invocations passed. | Each build ran the CAN and FlexRay fixtures, three PLCA fixtures and the edge comparison. Release also ran the link outage and shaping checks. |
| [CAN release follow-up](reports/black-box/70/README.md#release-follow-up), 31 December 2026 | All 12 fixtures passed. | Six CAN and six ISO-TP fixtures after the CAN rebuild. |
| [Reviews 69–71](reports/README.md), 31 December 2026 | All 144 invocations passed on the recorded inputs. | Each mode ran 21 SOME/IP checks, 50 CAN fixtures and one FlexRay fixture. The separate [PLCA traces](reports/black-box/72/events.txt) record two discrepancies. |
| [Reviews 64–68](reports/README.md), 31 December 2026 | All 136 invocations passed. | Each build ran two SOME/IP-TP checks, 15 CAN fixtures, two PLCA fixtures, 15 ISO-TP fixtures and 34 FlexRay fixtures. |
| [SOME/IP-TP, 31 December 2026](reports/black-box/63/README.md) | All 32 invocations passed. | Thirteen native fixtures and three scenario checkers in each build. |
| [PLCA coordinator status, 31 December 2026](reports/black-box/62/README.md) | All 18 invocations passed. | Coordinator timing in both modes, two release scenario checkers and fourteen debug reruns. |
| [Replay, braking and CAN, 31 December 2026](reports/black-box/61/README.md) | All six new files passed. | Two CAN fixtures in release, seven Python test methods including the Node.js replay harness and ten SUMO runs. |
| [Standards review 60, 31 December 2026](reports/black-box/60/README.md) | [Eight native invocations and two release scenario checks](reports/black-box/60/executions.csv) passed. | [Mixed addressing](protocol/isotp/CanTpMixedPadding.test), [response sizes](unit/SomeIpTpPartition_1.test), [session replacement](unit/SomeIpTpSession_1.test), [return codes](unit/SomeIpTpReturnCode_1.test) and CAM timestamps. |
| [Review 45 follow-up after 6d6ffe09](reports/black-box/45/6d6ffe09/README.md) | 292 affected invocations passed. | CAN sampling and CPM processing changed after the original review. |
| [Standards reviews 45–59, 31 December 2026](reports/black-box/59/README.md) | [525 passing invocations](reports/black-box/45/executions.csv) across 288 files. | [Descending responses](reports/black-box/49/README.md), [receiver clocks](reports/black-box/50/README.md), [repeated WAIT sequences](reports/black-box/51/README.md), [location expiry](reports/black-box/56/README.md) and [sampling phase](reports/black-box/58/README.md). |
| [Standards reviews 32–44, 31 December 2026](reports/black-box/34/README.md) | Five new tests passed in both builds. | [Sender permission](reports/black-box/32/README.md), [concurrent reassembly](reports/black-box/33/README.md), [redundant paths](reports/black-box/36/README.md), [duplex timing](reports/black-box/37/README.md) and [WAIT budgets](reports/black-box/38/README.md). |
| [SOME/IP-TP boundary and captures, 31 December 2026](reports/black-box/31/README.md) | Four unit fixtures and the capture checker passed in extended debug and release. | Seven serialized pieces across three response lengths. The capture checks event headers and delivery counts separately. |
| [Bridge, handover and receiver evidence, 30 December 2026](reports/black-box/30/README.md) | All 225 native fixtures passed in release and debug, along with 30 release checkers and two debug PC5 checks. | Indexed gates, clock recovery, PC5 signaling, CAN diagnostics, network readiness, freshness, revocation and waveform replay. |
| [Vehicle networks and receiver behavior, 30 December 2026](reports/black-box/29/README.md) | All 224 native fixtures passed in release and debug, along with 21 release checkers and a debug repeat of the new PC5 checker. | Bidirectional streams, multicast lookups, Announce qualification, sidelink control bits, Linux transport, paired shutdown, freshness and key revocation. |
| [End-station and receiver evidence, 30 December 2026](reports/black-box/28/README.md) | All 223 native fixtures passed in both release and debug, along with 17 release checkers and a debug repeat of the PC5 checker. | Competing queues, beacon loss, packet-driven master selection, directed aborts, clocks, PC5 admission, restart and independent facilities messages. |
| [Vehicle network and facilities evidence, 30 December 2026](reports/black-box/27/README.md) | All 222 native release fixtures, 14 release checkers and three debug fixtures passed. | Classical data lengths, transport deadlines, PLCA status, TSN paths, clock selection, sidelink capacity, restart and independent encodings. |
| [Receiver behavior and standards evidence, 30 December 2026](reports/black-box/26/README.md) | 41 release and 14 debug fixtures passed on extended INET. | ISO-TP interruptions, PC5 feedback comparisons, IVIM station filtering, AUTOSAR profiles, CAN XL, FlexRay and TSN boundaries. |
| [Signal bits, PC5 and vehicle profiles, 29 December 2026](reports/black-box/25/README.md) | Four independently reviewed files passed in extended debug and release. | Serial CRC order, late resource checks, feedback timing, IVIM bytes and speed requests, selective network wake-up and brake authentication. |
| [SOME/IP-TP sessions and receiver limits, 29 December 2026](reports/black-box/24/README.md) | Two independently reviewed files cover nine claims. | Session rollover, exact segment intervals, buffer limits, concurrent event IDs and configurable overlap handling. |
| [Transport and PC5 boundaries, 29 December 2026](reports/black-box/23/README.md) | Four independently reviewed files cover ten claims. PC5 passed in both modes on both INET builds. | Extended return addressing, Single Frame lengths, all five SOME/IP message type pairs and PC5 selection deadlines. |
| [Cellular recovery, 29 December 2026](reports/black-box/22/README.md) | 34 scenarios passed in both modes on both INET variants. | Receipt timeouts, one-way fallback, ordered recovery after relay outages and bidirectional traffic after radio detachment. |
| [Hybrid, PC5 and MEC cooperation, 29 December 2026](reports/black-box/21/README.md) | 26 scenarios passed in both modes on both INET variants. | Handover reception gaps, one-way radio failure, sidelink collisions and retries, crossing and platoon requests. |
| [Cellular warning delivery, 29 December 2026](reports/black-box/20/README.md) | 12 release runs passed on each INET build. | Four independently reviewed claims covering serving cells, packet reception, relay timing and brake actuation. |
| [Crossing prediction, 29 December 2026](reports/black-box/19/README.md) | 62 extended release runs passed. All 35 core rows matched debug. | Five independently reviewed claims and five altered traces rejected. The study retains the adverse near-miss result. |
| [Degraded perception, 29 December 2026](reports/black-box/18/README.md) | 148 extended release runs passed. All 16 core cases matched in debug. | Four independently reviewed claims, six altered traces rejected and a separate two-walker follow-up in both builds. |
| [Signalized junction, 29 December 2026](reports/black-box/17/README.md) | 55 runs passed per extended build. The CSV and replay data matched across modes. | Four independently reviewed claims, five altered observations rejected and 17 replay selections checked in Chromium. |
| [Cooperative emergency braking, 29 December 2026](reports/black-box/16/README.md) | 47 runs passed per extended build. The CSV and replay data matched across modes. | One independently reviewed checker, four altered observations rejected and eight existing vehicle cases repeated in release. |
| [Multi-object perception, 29 December 2026](reports/black-box/15/README.md) | 46 crossing runs and two native fixtures passed in each extended mode. | Debug and release summaries matched. Three altered release observations failed on replay. The full native suite was outside this review. |
| [Clock recovery and J1939 transport, 26 December 2026](reports/black-box/14/README.md) | 11 cases passed on stock and extended release builds. Extended debug results matched on replay. | Three timing and eight CAN scenarios. Seven altered observations failed as expected per build. Linux supplied two independent 20-byte exchanges. |
| [Automotive communications, 26 December 2026](reports/black-box/13/README.md) | 24 selected fixtures passed per build. Release comparisons passed in 76 extended and 49 stock runs. | The 49 wired runs are a subset repeated on stock INET. Five native negative controls failed as expected per build and five altered scenario observations failed on replay. |
| [Targeted coverage checks, 26 December 2026](reports/black-box/12/coverage-followup/README.md) | Six changed fixtures and the existing SOME/IP discovery fixture passed in each build. Seven negative controls failed as expected per build. | The runner verified 19 protocol verdicts per build. The VAM unit test separately checked four reference vectors. The last full run predates these changes. |
| [Local follow-up, 26 December 2026](reports/black-box/12/followup/README.md) | All 198 native fixtures passed in each build. The runner verified 272 protocol verdicts and 117 probe completions per build. | 163 files have per-run checks. The other 35 rely on fixture output expectations. Both builds passed 12 smoke scenarios and all five traffic awareness cases. |
| [Earlier GitHub Actions verification](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51604738269) | 197 native fixtures passed in each of debug and release. Each mode verified 272 protocol verdicts. | [CAN and FlexRay verification record](model-performance.md). A fixture can select several runs. Some unit fixtures use output comparisons instead of protocol verdicts. |
| Local Python checks, 26 December 2026 | All 106 tests in `make check-python` and three separate feature migration tests passed. | The runner tests use stand-ins. The local follow-up also exercised real simulator output. |
| Scenario checks | At `cdd9f86`, 17 scripts passed in 33 invocations. The repetition check ran only in release. | This is an earlier result. These scripts were not rerun for the inventory change. |
| Smoke and interoperability | The smoke suite checks scalar outcomes. The native suite includes replay of stored Vanetza messages. | The [external peer driver](protocol/itsg5/vanetza/run_interop.py) requires a separate run. A successful replay alone cannot establish live interoperability. |

The [ordinary push and pull request jobs](README.md#continuous-integration) run Python, smoke checks and five focused native fixtures with stock INET. The release job also runs the two wired comparison phases and the clock recovery and J1939 checks. A green push alone does not establish a full extended run. The figures above are snapshots. See the [file classifications](#quality-by-test-file) for the current inventory.

## Review basis

The [review history](reports/README.md) links each independent assessment to its findings and follow-up evidence.

The [targeted communications review](reports/black-box/13/README.md) covers 37 claims across five native fixtures and one release comparison script. Each file received a separate review. Its input hashes identify the reviewed changes after `08684f9`.

The [twelfth black-box review](reports/black-box/12/README.md) covered 237 files at `85c6f4a`. Its [follow-up](reports/black-box/12/followup/README.md) includes a separate review of each of the 15 files with source or claim changes. The additional claim covers per-run completion in the native runner.

The [coverage follow-up](reports/black-box/12/coverage-followup/README.md) adds ISO-TP wrong-sequence, CAN listen-only and SOME/IP provider fixtures. It also extends the VAM, LIN and FlexRay checks. Each of the six files received an independent review against its final claims.

The register starts with the independent black-box review of 943 claims in 229 files at `cdd9f86`. Reviewers used test sources, configuration, helpers and reference material. The review also challenged the tests with 47 native mutations, 16 CAM trace edits and seven other negative controls. Each failed for the intended reason. Those controls cover selected claims.

The register incorporates the subsequent CAN, ISO-TP, GeoNetworking and runner corrections through `c04c60f`, plus the classification checks introduced here. The five additional files are the [CAN counter test](protocol/can/Iso11898CounterPolarity.test), [smoke suite](smoke), [smoke runner tests](runner/test_smoke.py), [Vanetza driver](protocol/itsg5/vanetza/run_interop.py) and [inventory tests](runner/test_quality.py). The Review column identifies files still covered by the original baseline and those with a [fresh review](quality/reviews.csv). Each new or changed file needs [one reviewer selected by difficulty](quality/README.md#review-a-change).

## How to read the classifications

Each claim describes one behavior a test is meant to distinguish. Each file has one classification derived from those claims.

| Classification | Meaning for the file |
| --- | --- |
| **Supported** | Every recorded claim directly checks a cited requirement for the tested role, inputs and observation point. |
| **Regression** | Every claim checks a model choice, integration contract, tool behavior or a narrower outcome. These checks can be rigorous without establishing a standards requirement. |
| **Mixed** | The file contains both supported and regression claims. |
| **Weak** | A known counterexample can pass a claimed check. This takes priority over all other file labels. |
| **Unresolved** | A reference is missing or conflicting for at least one claim and no claim is weak. Other checks in that file can still be supported. |

For example, the [CAN filter test](protocol/can/Iso11898AcceptanceFilter.test) checks which identifiers a configured filter delivers and whether filtering leaves acknowledgment enabled. The chosen IDs are a regression case. The acknowledgment rule has independent standards support. The file is **Mixed**. Counts measure the recorded claims, so they cannot be used as a coverage percentage or a ranking of protocols.

The five earlier weak CAN claims were either strengthened or narrowed. In particular, the [XL sweep](protocol/can/Iso11898XlBerSweep.test) checks sampled rates and dependence between adjacent decisions. It cannot prove a probability law for every rate. The [controller fixture](protocol/can/Iso11898ControllerDecisions.test) distinguishes local error detection from cancellation by the simulated bus. Neither result establishes electrical behavior.

[How to classify a new test](quality/README.md) · [Running the tests](README.md)

<!-- Generated by quality/report.py below this line. -->

## Quality by test file

**185 files** have a [recorded review](quality/reviews.csv). The remaining **206** match the [initial baseline](quality/baseline.sha256).

| Classification | Files | Claims |
| --- | ---: | ---: |
| Supported | 51 | 427 |
| Regression | 215 | 1013 |
| Mixed | 118 | — |
| Weak | 0 | 0 |
| Unresolved | 7 | 7 |
| **Total** | **391** | **1447** |

## Open claims

**mixed-012** · [Iso15765CanFdAndAddressing.test](protocol/isotp/Iso15765CanFdAndAddressing.test) · unresolved

Does extended addressing require the target in the first CAN data byte? · ISO 15765-2:2024 preview 10.3

Both MACs check the complete CAN payload for the same packet tree, starting with 55 or 33 hex. The available preview stops before the extended mapping. Verify the byte position in ISO 15765-2:2024 §10.3.4.

**mixed-038** · [Iso15765SingleAndMultiFrame.test](protocol/isotp/Iso15765SingleAndMultiFrame.test) · unresolved

Which filler values does the applicable padding profile permit? · ISO 15765-2:2024 preview 11.3.2 unavailable

The receiver sees 0xCC padding before reassembly on the Classical Single Frame and both final Consecutive Frames. The available preview omits the padding rules. Consult full padding and optimization clauses before asserting configurability.

**radio-057** · [GeoNetworkingOrientedGbc.test](protocol/itsg5/GeoNetworkingOrientedGbc.test) · unresolved

Must a GeoBroadcast preserve the two distinct requested dimensions? · TS 103 836-4-1 V2.2.1 Tables 14,36,38

Table 36 copies the first request dimension into both fields. Tables 14 and 38 distinguish the axes. The fixture checks 40 m and 20 m on both sends and at delivery. Confirm source mapping with corrected Table 36 and preserve distinct axes as model policy.

**radio-NV01** · [SpatemDissemination.test](protocol/itsg5/SpatemDissemination.test) · unresolved

Does TimeMark require the indefinite value at exactly one hour? · TS 103 301 V2.3.1 DSRC.asn 1873–1887

RODAS uses 36000 at equality to avoid repeating the publication tick. The definition specifies 36000 only for times beyond one hour. Keep equality as model policy and seek clarification on exactly 3600 s.

**radio-090** · [VanetzaInteroperability.test](protocol/itsg5/VanetzaInteroperability.test) · unresolved

Which single-hop broadcast octets carry DCC-MCO? · TS 103 836-4-2 V2.1.1 §6.3.3 table 3 vs TS 103 836-4-1 V2.2.1 §9.8.4

Both outgoing single-hop packets must carry 99 00 08 00 at offsets 36–39. The pinned peer agrees. Part 4-2 Table 3 gives 40–43, which overlaps the tested BTP header. Resolve edition discrepancy with corrected table and retain peer check separately.

**radio-112** · [ItsG5Profile2Formats.test](protocol/wifi/itsg5/ItsG5Profile2Formats.test) · unresolved

Must the NGV responder set ACK Duration/ID to 2 µs in run 10? · IEEE 802.11-2024 §§9.2.5.6–7,31.2.1

ACK subtraction gives 96−32−64=0 under §9.2.5.6. The 2 µs override names §9.2.5.7 which excludes those ACKs. Seek corrected cross-reference and keep run 10 as a model check.

**radio-121** · [NgvPpdu.test](protocol/wifi/itsg5/NgvPpdu.test) · unresolved

Which coefficient order determines the four transmitted NGV-SIG CRC bits? · IEEE 802.11-2024 Table 32-10 and §27.3.11.7.3

The test expects the four high coefficients first consistent with the HE worked example and u-blox. Polynomial labels put c0 through c3 at the high end but the text sends c7 through c4. Resolve polynomial and example discrepancy with an authoritative NGV vector.

## File inventory

The example column highlights one claim. The counts cover all claims in the [register](quality/claims.csv), including the supported and regression claims in files with open questions.

| Directory | Files | Supported | Regression | Mixed | Weak | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [`examples/automotive`](#examplesautomotive) | 3 | 0 | 3 | 0 | 0 | 0 |
| [`examples/automotive/acf`](#examplesautomotiveacf) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`examples/automotive/authentication`](#examplesautomotiveauthentication) | 7 | 0 | 7 | 0 | 0 | 0 |
| [`examples/automotive/awareness`](#examplesautomotiveawareness) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`examples/automotive/backbone`](#examplesautomotivebackbone) | 6 | 0 | 6 | 0 | 0 | 0 |
| [`examples/automotive/connected`](#examplesautomotiveconnected) | 2 | 0 | 1 | 1 | 0 | 0 |
| [`examples/automotive/ecu`](#examplesautomotiveecu) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`examples/automotive/edge`](#examplesautomotiveedge) | 2 | 0 | 2 | 0 | 0 | 0 |
| [`examples/automotive/emergency`](#examplesautomotiveemergency) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`examples/automotive/freshness`](#examplesautomotivefreshness) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`examples/automotive/gateway`](#examplesautomotivegateway) | 2 | 0 | 2 | 0 | 0 | 0 |
| [`examples/automotive/import`](#examplesautomotiveimport) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`examples/automotive/intersection`](#examplesautomotiveintersection) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`examples/automotive/ivim`](#examplesautomotiveivim) | 5 | 0 | 5 | 0 | 0 | 0 |
| [`examples/automotive/j1939`](#examplesautomotivej1939) | 2 | 0 | 2 | 0 | 0 | 0 |
| [`examples/automotive/lin`](#examplesautomotivelin) | 1 | 0 | 0 | 1 | 0 | 0 |
| [`examples/automotive/management`](#examplesautomotivemanagement) | 2 | 0 | 2 | 0 | 0 | 0 |
| [`examples/automotive/merge`](#examplesautomotivemerge) | 1 | 0 | 0 | 1 | 0 | 0 |
| [`examples/automotive/perception`](#examplesautomotiveperception) | 3 | 0 | 3 | 0 | 0 | 0 |
| [`examples/automotive/platform`](#examplesautomotiveplatform) | 6 | 0 | 5 | 1 | 0 | 0 |
| [`examples/automotive/policing`](#examplesautomotivepolicing) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`examples/automotive/readiness`](#examplesautomotivereadiness) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`examples/automotive/reconnect`](#examplesautomotivereconnect) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`examples/automotive/recovery`](#examplesautomotiverecovery) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`examples/automotive/resilience`](#examplesautomotiveresilience) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`examples/automotive/sidelink`](#examplesautomotivesidelink) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`examples/automotive/sign`](#examplesautomotivesign) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`examples/automotive/signals`](#examplesautomotivesignals) | 2 | 0 | 0 | 2 | 0 | 0 |
| [`examples/automotive/trailer`](#examplesautomotivetrailer) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`examples/automotive/tsn30`](#examplesautomotivetsn30) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`examples/automotive/unlock`](#examplesautomotiveunlock) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`examples/automotive/vehicle`](#examplesautomotivevehicle) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`examples/automotive/wakeup`](#examplesautomotivewakeup) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`python/rodas/automotive`](#pythonrodasautomotive) | 8 | 0 | 6 | 2 | 0 | 0 |
| [`showcases/flexray/tests`](#showcasesflexraytests) | 3 | 0 | 3 | 0 | 0 | 0 |
| [`showcases/wireless/itsg5/replay`](#showcaseswirelessitsg5replay) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`showcases/wireless/itsg5/salzburg`](#showcaseswirelessitsg5salzburg) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`tests`](#tests) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`tests/misc/automotive`](#testsmiscautomotive) | 12 | 2 | 10 | 0 | 0 | 0 |
| [`tests/misc/cellular`](#testsmisccellular) | 14 | 2 | 8 | 4 | 0 | 0 |
| [`tests/misc/featurestate`](#testsmiscfeaturestate) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`tests/misc/someip`](#testsmiscsomeip) | 4 | 3 | 0 | 1 | 0 | 0 |
| [`tests/misc/sumo`](#testsmiscsumo) | 32 | 0 | 31 | 1 | 0 | 0 |
| [`tests/module`](#testsmodule) | 32 | 2 | 25 | 5 | 0 | 0 |
| [`tests/protocol/can`](#testsprotocolcan) | 53 | 7 | 10 | 36 | 0 | 0 |
| [`tests/protocol/flexray`](#testsprotocolflexray) | 77 | 28 | 28 | 21 | 0 | 0 |
| [`tests/protocol/isotp`](#testsprotocolisotp) | 15 | 2 | 8 | 3 | 0 | 2 |
| [`tests/protocol/itsg5`](#testsprotocolitsg5) | 15 | 0 | 4 | 8 | 0 | 3 |
| [`tests/protocol/itsg5/vanetza`](#testsprotocolitsg5vanetza) | 1 | 0 | 1 | 0 | 0 | 0 |
| [`tests/protocol/lin`](#testsprotocollin) | 3 | 0 | 0 | 3 | 0 | 0 |
| [`tests/protocol/someip`](#testsprotocolsomeip) | 2 | 0 | 0 | 2 | 0 | 0 |
| [`tests/protocol/wifi/itsg5`](#testsprotocolwifiitsg5) | 10 | 0 | 1 | 7 | 0 | 2 |
| [`tests/runner`](#testsrunner) | 7 | 0 | 7 | 0 | 0 | 0 |
| [`tests/unit`](#testsunit) | 36 | 5 | 12 | 19 | 0 | 0 |

### `examples/automotive`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check_communications.py](../examples/automotive/check_communications.py) | gpt-6.2-sol | Regression | 0 | 15 | 0 | Salzburg reception and braking controls |
| [check_prediction.py](../examples/automotive/check_prediction.py) | gpt-6.2-sol | Regression | 0 | 5 | 0 | Repeated and angled crossings |
| [check_timing_transport.py](../examples/automotive/check_timing_transport.py) | gpt-6.2-sol | Regression | 0 | 7 | 0 | Distinguish a missing update from a drifting clock |

### `examples/automotive/acf`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/acf/check.py) | gpt-6.2-sol | Regression | 0 | 6 | 0 | Reconstruct the expected forward Ethernet payloads from identified CAN inputs and compare delivered CAN frames in order |

### `examples/automotive/authentication`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/authentication/check.py) | gpt-6.2-sol | Regression | 0 | 5 | 0 | Source CAN FD brake snapshots match reference bytes for four protection choices in three route configurations |
| [check_autosar27.py](../examples/automotive/authentication/check_autosar27.py) | gpt-6.2-sol | Regression | 0 | 4 | 0 | Configured checkpoint and synthetic key switch and restart |
| [check_autosar28.py](../examples/automotive/authentication/check_autosar28.py) | gpt-6.2-sol | Regression | 0 | 2 | 0 | Lock preparation for CAN NM sleep across three configured peer scenarios |
| [check_control_edges.py](../examples/automotive/authentication/check_control_edges.py) | gpt-6.2-sol | Regression | 0 | 2 | 0 | Combined ready and repeat |
| [check_reservation.py](../examples/automotive/authentication/check_reservation.py) | gpt-6.2-sol | Regression | 0 | 1 | 0 | Reserved freshness on configured restart |
| [check_sync29.py](../examples/automotive/authentication/check_sync29.py) | gpt-6.2-sol | Regression | 0 | 2 | 0 | Two CAN channel readiness and coordinated sleep |
| [check_sync30.py](../examples/automotive/authentication/check_sync30.py) | gpt-6.2-sol | Regression | 0 | 2 | 0 | Two independent CAN nodes advertise and withdraw shutdown readiness |

### `examples/automotive/awareness`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/awareness/check.py) | gpt-6.2-sol | Regression | 0 | 6 | 0 | VAM totals and motion extrema |

### `examples/automotive/backbone`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/backbone/check.py) | gpt-6.2-sol | Regression | 0 | 5 | 0 | Both receiving applications reconcile every offered release by 30 ms in each scheduling case |
| [check_announce.py](../examples/automotive/backbone/check_announce.py) | gpt-6.2-sol | Regression | 0 | 3 | 0 | Ethernet capture of simulated Announce packets contains configured PTP priority and identity fields |
| [check_clock29.py](../examples/automotive/backbone/check_clock29.py) | gpt-6.2-sol | Regression | 0 | 3 | 0 | Announce hop boundary and two-message selection trace |
| [check_clock30.py](../examples/automotive/backbone/check_clock30.py) | gpt-6.2-sol | Regression | 0 | 3 | 0 | Multi-entry Path Trace bytes and loop selection |
| [check_clock_recovery.py](../examples/automotive/backbone/check_clock_recovery.py) | gpt-6.2-sol | Regression | 0 | 1 | 0 | Deferred port selection with first Follow_Up loss configured |
| [check_selection.py](../examples/automotive/backbone/check_selection.py) | gpt-6.2-sol | Regression | 0 | 3 | 0 | Selection follows injected priority change and tied candidate fields and candidate expiry |

### `examples/automotive/connected`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/connected/check.py) | Baseline | Mixed | 1 | 10 | 0 | CAM generationDeltaTime field semantics |
| [check_multi.py](../examples/automotive/connected/check_multi.py) | Baseline | Regression | 0 | 9 | 0 | Active counts and actuator serials |

### `examples/automotive/ecu`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/ecu/check.py) | Baseline | Regression | 0 | 6 | 0 | Preemption, equal priority, repeated jobs and starvation |

### `examples/automotive/edge`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/edge/check.py) | gpt-6.2-sol | Regression | 0 | 3 | 0 | One matching receiver capture record per source per release window in each CAN FD and PLCA run |
| [check_waveform30.py](../examples/automotive/edge/check_waveform30.py) | gpt-6.2-sol | Regression | 0 | 1 | 0 | Replay a captured frame through an independent ideal circuit |

### `examples/automotive/emergency`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/emergency/check.py) | gpt-6.2-sol | Regression | 0 | 3 | 0 | Sampled collision course and braking response |

### `examples/automotive/freshness`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/freshness/check.py) | gpt-6.2-sol | Regression | 0 | 5 | 0 | Wrap and forward window boundaries |

### `examples/automotive/gateway`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check_results.py](../examples/automotive/gateway/check_results.py) | Baseline | Regression | 0 | 5 | 0 | Admission and delivery accounting |
| [check_routing.py](../examples/automotive/gateway/check_routing.py) | Baseline | Regression | 0 | 6 | 0 | FIFO, overflow and outage |

### `examples/automotive/import`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/import/check.py) | gpt-6.2-sol | Regression | 0 | 6 | 0 | Restricted ARXML reproduces hand-configured CAN releases and receiver capture |

### `examples/automotive/intersection`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/intersection/check.py) | gpt-6.2-sol | Regression | 0 | 4 | 0 | Renewal and a second encounter |

### `examples/automotive/ivim`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check_credentials.py](../examples/automotive/ivim/check_credentials.py) | gpt-6.2-sol | Regression | 0 | 1 | 0 | Signed IVIM outcomes after station credential replacement with matching and different receiver roots |
| [check_distribution30.py](../examples/automotive/ivim/check_distribution30.py) | gpt-6.2-sol | Regression | 0 | 1 | 0 | Distributed revocation notices and subsequent IVIM acceptance |
| [check_peer.py](../examples/automotive/ivim/check_peer.py) | gpt-6.2-sol | Regression | 0 | 2 | 0 | Apply an independently signed Pycrate station sequence to a finite segment |
| [check_revocation29.py](../examples/automotive/ivim/check_revocation29.py) | gpt-6.2-sol | Regression | 0 | 1 | 0 | Subject key revocation with agreeing trust roots |
| [check_signed.py](../examples/automotive/ivim/check_signed.py) | gpt-6.2-sol | Regression | 0 | 2 | 0 | Signed allowlisted versus disallowed station |

### `examples/automotive/j1939`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check_abort.py](../examples/automotive/j1939/check_abort.py) | gpt-6.2-sol | Regression | 0 | 3 | 0 | Refusal and missing grant produce directed aborts |
| [check_peer29.py](../examples/automotive/j1939/check_peer29.py) | gpt-6.2-sol | Regression | 0 | 3 | 0 | Directed short RTS refusal |

### `examples/automotive/lin`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/lin/check.py) | Baseline | Mixed | 2 | 5 | 0 | Protected IDs, collision recovery and pending sporadic order |

### `examples/automotive/management`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/management/check.py) | gpt-6.2-sol | Regression | 0 | 6 | 0 | Logical management transitions and restart in the configured three-controller runs |
| [check_autosar_next.py](../examples/automotive/management/check_autosar_next.py) | gpt-6.2-sol | Regression | 0 | 3 | 0 | CAN NM transmit status |

### `examples/automotive/merge`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/merge/check.py) | Baseline | Mixed | 1 | 4 | 0 | CAM generationDeltaTime field semantics |

### `examples/automotive/perception`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/perception/check.py) | gpt-6.2-sol | Regression | 0 | 9 | 0 | Private roadwork update cancellation replay and expiry |
| [check_cpm.py](../examples/automotive/perception/check_cpm.py) | gpt-6.2-sol | Regression | 0 | 3 | 0 | Logged pedestrian CPMs decode and re-encode with the adapted Pycrate schemas and follow the selected 500 ms refresh |
| [check_multi.py](../examples/automotive/perception/check_multi.py) | gpt-6.2-sol | Regression | 0 | 4 | 0 | Compare two walker list orders and reports from a moving observer |

### `examples/automotive/platform`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/platform/check.py) | Baseline | Regression | 0 | 10 | 0 | Run identity and exported series |
| [check_repetition.py](../examples/automotive/platform/check_repetition.py) | Baseline | Mixed | 1 | 8 | 0 | Duplicate handling |
| [check_sink.py](../examples/automotive/platform/check_sink.py) | Baseline | Regression | 0 | 4 | 0 | Stopped and crashed actuator |
| [check_visualization.py](../examples/automotive/platform/check_visualization.py) | Baseline | Regression | 0 | 2 | 0 | Paired configuration |
| [test_experiments.py](../examples/automotive/platform/test_experiments.py) | Baseline | Regression | 0 | 4 | 0 | Inventory and declared table paths |
| [test_risk_analysis.py](../examples/automotive/platform/test_risk_analysis.py) | gpt-6.2-sol | Regression | 0 | 3 | 0 | For four synthetic matched episodes, the sensitivity table agrees with direct replay for the initial draw and the contact summaries over 500 redraws at all five radii and both estimated-capability policies. |

### `examples/automotive/policing`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/policing/check.py) | gpt-6.2-sol | Regression | 0 | 5 | 0 | Check additional camera admission by ingress frame size, periodic gate and two-colour meter |

### `examples/automotive/readiness`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/readiness/check.py) | gpt-6.2-sol | Regression | 0 | 3 | 0 | Matching activity starts the readiness delay and delivery and confirmation follow a retry |

### `examples/automotive/reconnect`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/reconnect/check.py) | gpt-6.2-sol | Regression | 0 | 3 | 0 | NAME conflict and reconnect update broadcast transport sender addresses |

### `examples/automotive/recovery`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/recovery/check.py) | gpt-6.2-sol | Regression | 0 | 1 | 0 | Door records both UDP and CAN service delays and separate gateway and peer state intervals |

### `examples/automotive/resilience`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/resilience/check.py) | gpt-6.2-sol | Regression | 0 | 4 | 0 | Bounded braking with missing observations |

### `examples/automotive/sidelink`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/sidelink/check.py) | gpt-6.2-sol | Regression | 0 | 3 | 0 | Both bearers submit identical sequences of ten 54-byte warnings at each placement and accepted bytes match the source |

### `examples/automotive/sign`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/sign/check.py) | gpt-6.2-sol | Regression | 0 | 3 | 0 | Fixed sign recognition and entry speed comparison |

### `examples/automotive/signals`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/signals/check.py) | Baseline | Mixed | 1 | 1 | 0 | Classical CAN ID, length, flags and reserved byte in full records |
| [check_dynamic.py](../examples/automotive/signals/check_dynamic.py) | Baseline | Mixed | 1 | 7 | 0 | LIN signal bit order and recessive unused bits |

### `examples/automotive/trailer`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check_peer30.py](../examples/automotive/trailer/check_peer30.py) | gpt-6.2-sol | Regression | 0 | 2 | 0 | Competing NAME ordering and directed traffic after reconnection |

### `examples/automotive/tsn30`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check_bridge30.py](../examples/automotive/tsn30/check_bridge30.py) | gpt-6.2-sol | Regression | 0 | 3 | 0 | Indexed ingress on five- and ten-port bridges |

### `examples/automotive/unlock`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/unlock/check.py) | gpt-6.2-sol | Regression | 0 | 4 | 0 | LIN sleep and wake followed by a numbered listener request |

### `examples/automotive/vehicle`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/vehicle/check.py) | gpt-6.2-sol | Regression | 0 | 4 | 0 | One authenticated brake snapshot across two CAN FD captures and a tunnel |

### `examples/automotive/wakeup`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../examples/automotive/wakeup/check.py) | gpt-6.2-sol | Regression | 0 | 1 | 0 | After LIN wake only Door records request 42, an unlock delay and the two numbered CAN frames |

### `python/rodas/automotive`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [test_cam_trace.py](../python/rodas/automotive/test_cam_trace.py) | Baseline | Regression | 0 | 1 | 0 | Discriminate position fixes and receipt from generation across timestamp wrap |
| [test_campaign.py](../python/rodas/automotive/test_campaign.py) | Baseline | Regression | 0 | 9 | 0 | Interrupted simulation recovery |
| [test_dbc.py](../python/rodas/automotive/test_dbc.py) | Baseline | Regression | 0 | 4 | 0 | Mixed endian and signed encoding |
| [test_fibex.py](../python/rodas/automotive/test_fibex.py) | Baseline | Mixed | 1 | 4 | 0 | Offline header CRC values |
| [test_runtime.py](../python/rodas/automotive/test_runtime.py) | Baseline | Mixed | 5 | 6 | 0 | Little-endian signals and recessive unused bits |
| [test_scave.py](../python/rodas/automotive/test_scave.py) | Baseline | Regression | 0 | 1 | 0 | Check reuse, invalidation and failed exports |
| [test_t1s.py](../python/rodas/automotive/test_t1s.py) | gpt-6.2-sol | Regression | 0 | 2 | 0 | Data symbol and differential Manchester transition schedule |
| [test_t1s_phase.py](../python/rodas/automotive/test_t1s_phase.py) | gpt-6.2-sol | Regression | 0 | 1 | 0 | Select externally specified early and late samples within each half-bit and reject seven invalid offsets on a 2 ns grid |

### `showcases/flexray/tests`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [test_application_analysis.py](../showcases/flexray/tests/test_application_analysis.py) | Baseline | Regression | 0 | 6 | 0 | Delivery and deadlines by destination |
| [test_buffer_analysis.py](../showcases/flexray/tests/test_buffer_analysis.py) | Baseline | Regression | 0 | 6 | 0 | Single-shot snapshot horizon |
| [test_wire_analysis.py](../showcases/flexray/tests/test_wire_analysis.py) | Baseline | Regression | 0 | 5 | 0 | Interval union and clipping |

### `showcases/wireless/itsg5/replay`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [test_connected.py](../showcases/wireless/itsg5/replay/test_connected.py) | Baseline | Regression | 0 | 6 | 0 | Control chain and observation joins |

### `showcases/wireless/itsg5/salzburg`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](../showcases/wireless/itsg5/salzburg/check.py) | gpt-6.2-sol | Regression | 0 | 6 | 0 | Replay the two recorded paths at their sample times |

### `tests`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [smoke](smoke) | gpt-6.2-sol | Regression | 0 | 1 | 0 | Eleven configurations produce the expected delivery, scheduling and loss counters |

### `tests/misc/automotive`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check_duplex.py](misc/automotive/check_duplex.py) | gpt-6.2-sol | Regression | 0 | 1 | 0 | Observe overlapping opposite transmissions on a 100 Mbps bridge to station link and separate them by changing the server launch |
| [check_ethernet28.py](misc/automotive/check_ethernet28.py) | gpt-6.2-sol | Regression | 0 | 2 | 0 | Simultaneous ATS and two CBS bursts with swapped destination ports |
| [check_facilities_peer.py](misc/automotive/check_facilities_peer.py) | gpt-6.2-sol | Regression | 0 | 3 | 0 | Independent encoding of captured CAM |
| [check_profiles.py](misc/automotive/check_profiles.py) | gpt-6.2-sol | Regression | 0 | 4 | 0 | Repeat request during normal operation |
| [check_redundancy.py](misc/automotive/check_redundancy.py) | gpt-6.2-sol | Regression | 0 | 2 | 0 | Separate the configured wheel stream from camera and radar traffic on two zonal paths |
| [check_stream_identity.py](misc/automotive/check_stream_identity.py) | gpt-6.2-sol | Regression | 0 | 2 | 0 | Distinct path lengths |
| [check_tsn27.py](misc/automotive/check_tsn27.py) | gpt-6.2-sol | Regression | 0 | 3 | 0 | 64 end-station filters and SDU boundary |
| [check_tsn29.py](misc/automotive/check_tsn29.py) | gpt-6.2-sol | Regression | 0 | 5 | 0 | Bidirectional VLAN admission for untagged, priority tagged, and VLAN 10 frames |
| [check_tsn_boundaries.py](misc/automotive/check_tsn_boundaries.py) | gpt-6.2-sol | Regression | 0 | 2 | 0 | Measure primary receipt expiry after three updates with two timeout counts and check recovery |
| [check_vector_recovery.py](misc/automotive/check_vector_recovery.py) | gpt-6.2-sol | Supported | 2 | 0 | 0 | Pass the inclusive +2 forward boundary and discard both copies at +3 and +4 with a two-position shared recovery history and no intervening reset |
| [check_vector_reordering.py](misc/automotive/check_vector_reordering.py) | gpt-6.2-sol | Supported | 2 | 0 | 0 | Shared vector recovery accepts an unseen older frame inside the negative history boundary and rejects it at the boundary |
| [test_emergency_replay.py](misc/automotive/test_emergency_replay.py) | gpt-6.2-sol | Regression | 0 | 2 | 0 | At three seek times the replay controls show the most recent speed, visibility and queue depth and count non-null acceptances through the selected time. |

### `tests/misc/cellular`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check.py](misc/cellular/check.py) | gpt-6.2-sol | Regression | 0 | 13 | 0 | Stationary and moving NR serving cells and bidirectional traffic |
| [check_pc5_27.py](misc/cellular/check_pc5_27.py) | gpt-6.2-sol | Regression | 0 | 2 | 0 | Selection changes with MCS in the configured pool |
| [check_pc5_28.py](misc/cellular/check_pc5_28.py) | gpt-6.2-sol | Regression | 0 | 3 | 0 | Restricted RRC pool encoding controls candidate count and SCI bytes |
| [check_pc5_29.py](misc/cellular/check_pc5_29.py) | gpt-6.2-sol | Regression | 0 | 4 | 0 | SCI information bits in one and two subchannel pool configurations |
| [check_pc5_30.py](misc/cellular/check_pc5_30.py) | gpt-6.2-sol | Mixed | 1 | 2 | 0 | Bounded two-resource SCI fields |
| [check_pc5_capacity_table.py](misc/cellular/check_pc5_capacity_table.py) | gpt-6.1-terra | Regression | 0 | 1 | 0 | Compare stored capacities against a native fixed-pool query |
| [check_pc5_messages.py](misc/cellular/check_pc5_messages.py) | gpt-6.2-sol | Supported | 1 | 0 | 0 | Bounded PC5-S request accept and reject bytes |
| [check_pool_coverage.py](misc/cellular/check_pool_coverage.py) | gpt-6.2-sol | Mixed | 2 | 1 | 0 | The shared selector distinguishes target-carrier coverage from inter-carrier provisioning in decoded cell scans |
| [check_pool_monitoring.py](misc/cellular/check_pool_monitoring.py) | gpt-6.2-sol | Mixed | 2 | 1 | 0 | The supplied common receive map gates SCI and data while transmit configuration changes |
| [check_pool_rrc.py](misc/cellular/check_pool_rrc.py) | gpt-6.2-sol | Supported | 3 | 0 | 0 | Reassemble the supplied UPER SIB12 segments before using the common transmit map across tag and cell changes |
| [check_pool_transition.py](misc/cellular/check_pool_transition.py) | gpt-6.2-sol | Mixed | 1 | 3 | 0 | The scripted Mode 2 selector keeps the previous time pool through acquisition and switches after the new source is supplied |
| [check_sidelink.py](misc/cellular/check_sidelink.py) | gpt-6.2-sol | Regression | 0 | 3 | 0 | Priority-dependent candidates and slot clocks |
| [check_window.py](misc/cellular/check_window.py) | gpt-6.2-sol | Regression | 0 | 2 | 0 | Compare the slot 810 selection windows and reset decisions |
| [test_pc5_replay.py](misc/cellular/test_pc5_replay.py) | gpt-6.2-sol | Regression | 0 | 5 | 0 | Preserve input order and repeated slots when projecting control reports across two overlapping sensing windows. |

### `tests/misc/featurestate`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [test_itsg5_upgrade.py](misc/featurestate/test_itsg5_upgrade.py) | Baseline | Regression | 0 | 3 | 0 | Missing automotive prerequisites |

### `tests/misc/someip`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [check_boundaries.py](misc/someip/check_boundaries.py) | gpt-6.2-sol | Supported | 2 | 0 | 0 | Transmit three ordered protected notifications to each of two destinations with exact headers and spans |
| [check_policy.py](misc/someip/check_policy.py) | gpt-6.2-sol | Supported | 2 | 0 | 0 | Segment wheel telemetry only when enabled in the configured unicast scenario |
| [check_reordered.py](misc/someip/check_reordered.py) | gpt-6.2-sol | Supported | 1 | 0 | 0 | Deliver complete protected WheelSpeed notifications in ascending and descending offset order |
| [check_tp.py](misc/someip/check_tp.py) | gpt-6.2-sol | Mixed | 3 | 1 | 0 | Distinct sessions per segmented wheel event |

### `tests/misc/sumo`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [AutomotiveEventChainCanvasVisualizer_1.test](misc/sumo/AutomotiveEventChainCanvasVisualizer_1.test) | gpt-6.2-sol | Regression | 0 | 3 | 0 | Panel presence follows display setting in both gateway states |
| [AutomotiveEventChainCanvasVisualizer_2.test](misc/sumo/AutomotiveEventChainCanvasVisualizer_2.test) | Baseline | Regression | 0 | 2 | 0 | One exact Ethernet verification and no slot 3 receipt or brake acceptance during the cut scenario |
| [ProtectedBrakeExpiry.test](misc/sumo/ProtectedBrakeExpiry.test) | gpt-6.2-sol | Regression | 0 | 1 | 0 | Exact expiry after checking a protected snapshot |
| [SumoDynamicHost.test](misc/sumo/SumoDynamicHost.test) | gpt-6.2-sol | Regression | 0 | 4 | 0 | Sampled hosts have distinct bindings, addresses and antenna positions before sending |
| [SumoDynamicPedestrian.test](misc/sumo/SumoDynamicPedestrian.test) | Baseline | Regression | 0 | 4 | 0 | Pedestrian creation requires observation |
| [SumoEmbeddedSession.test](misc/sumo/SumoEmbeddedSession.test) | Baseline | Regression | 0 | 4 | 0 | Two embedded opens restart the same initial traffic |
| [SumoItsG5.test](misc/sumo/SumoItsG5.test) | gpt-6.2-sol | Mixed | 9 | 2 | 0 | Encoded CAM time equals configured position determination time modulo 65536 |
| [SumoItsG5Intersection.test](misc/sumo/SumoItsG5Intersection.test) | Baseline | Regression | 0 | 8 | 0 | Both live vehicles receive the configured MAPEM ingress connection and signal group |
| [SumoLaneAreaDetector.test](misc/sumo/SumoLaneAreaDetector.test) | gpt-6.2-sol | Regression | 0 | 2 | 0 | Both backends report detector entry, halt, movement and exit |
| [SumoMobility.test](misc/sumo/SumoMobility.test) | Baseline | Regression | 0 | 4 | 0 | Step completion follows paired mobility notifications and exposes current poses for accepted ticks only |
| [SumoPedestrianMobility.test](misc/sumo/SumoPedestrianMobility.test) | Baseline | Regression | 0 | 4 | 0 | Vehicle and pedestrian share a name with independent bindings and invalid binds rejected |
| [SumoPedestrianObservation.test](misc/sumo/SumoPedestrianObservation.test) | Baseline | Regression | 0 | 3 | 0 | Unavailable and riding people retain trip events without usable samples |
| [SumoPhysicalEnvironment.test](misc/sumo/SumoPhysicalEnvironment.test) | Baseline | Regression | 0 | 3 | 0 | Roadside and live vehicle antennas follow rotated station offsets |
| [SumoRoadOsgVisualization.test](misc/sumo/SumoRoadOsgVisualization.test) | Baseline | Regression | 0 | 3 | 0 | Scene creation, display suppression and viewpoint selection follow configured modes |
| [SumoRouteControl.test](misc/sumo/SumoRouteControl.test) | Baseline | Regression | 0 | 3 | 0 | Live detour changes the branch on both adapters |
| [SumoSignalAdvisory.test](misc/sumo/SumoSignalAdvisory.test) | Baseline | Regression | 0 | 2 | 0 | Stale, future, foreign, wrong movement and ending advisories yield no speed command |
| [SumoSpeedControl.test](misc/sumo/SumoSpeedControl.test) | Baseline | Regression | 0 | 4 | 0 | A 135 ms speed request changes the 300 ms sample and a 200 ms request changes the 400 ms sample |
| [SumoSynchronization.test](misc/sumo/SumoSynchronization.test) | Baseline | Regression | 0 | 3 | 0 | Invalid clock configurations fail at startup |
| [SumoTraCISession.test](misc/sumo/SumoTraCISession.test) | Baseline | Regression | 0 | 6 | 0 | Repeated TraCI opens start with fresh traffic |
| [SumoTrafficLightControl.test](misc/sumo/SumoTrafficLightControl.test) | Baseline | Regression | 0 | 2 | 0 | The active phase is refused and stale and conflicting requests leave the first current request per light |
| [SumoTrafficLightOffsetTiming.test](misc/sumo/SumoTrafficLightOffsetTiming.test) | Baseline | Regression | 0 | 1 | 0 | Offset program reports absolute switch times before and after the transition on both backends |
| [SumoTrafficLightOsgVisualization.test](misc/sumo/SumoTrafficLightOsgVisualization.test) | Baseline | Regression | 0 | 3 | 0 | Shared link indices produce two vehicle signals and distinct priority, permissive and yellow displays |
| [SumoTrafficLightTiming.test](misc/sumo/SumoTrafficLightTiming.test) | Baseline | Regression | 0 | 2 | 0 | Both adapters retain the old phase at the switch estimate |
| [SumoTrafficOsgVisualization.test](misc/sumo/SumoTrafficOsgVisualization.test) | Baseline | Regression | 0 | 2 | 0 | Shared vehicle and pedestrian IDs have distinct scene lifetimes with and without equipment |
| [SumoVehicleApproach.test](misc/sumo/SumoVehicleApproach.test) | Baseline | Regression | 0 | 3 | 0 | Two vehicles in one lane see distinct downstream links |
| [SumoVehicleEquipment.test](misc/sumo/SumoVehicleEquipment.test) | Baseline | Regression | 0 | 3 | 0 | Selection follows ID, type and seeded equipment rate across two first-sample subsets |
| [SumoVehicleGeometry.test](misc/sumo/SumoVehicleGeometry.test) | Baseline | Regression | 0 | 2 | 0 | A fixed 5.9 GHz path is obstructed only during the sampled truck crossing |
| [check-followup-showcases.py](misc/sumo/check-followup-showcases.py) | Baseline | Regression | 0 | 20 | 0 | Vehicle marker invariance |
| [check-intersections.py](misc/sumo/check-intersections.py) | Baseline | Regression | 0 | 9 | 0 | Trip coverage |
| [check-showcase-backends.py](misc/sumo/check-showcase-backends.py) | gpt-6.1-terra | Regression | 0 | 2 | 0 | In the basic showcase General run 0 the default records embedded SUMO and the override records TraCI. Both record one reception from below at the follower MAC. |
| [check-showcase.py](misc/sumo/check-showcase.py) | Baseline | Regression | 0 | 4 | 0 | Traffic tick and identity coverage with mobility pose fidelity |
| [test_buildings.py](misc/sumo/test_buildings.py) | Baseline | Regression | 0 | 3 | 0 | Selected footprint |

### `tests/module`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [AutomotiveBusCanvasVisualizer_1.test](module/AutomotiveBusCanvasVisualizer_1.test) | Baseline | Regression | 0 | 2 | 0 | LIN panel switches with displayBus and reports the synthetic header and missing response |
| [CanLatestValueQueueReentry.test](module/CanLatestValueQueueReentry.test) | gpt-6.2-sol | Regression | 0 | 2 | 0 | Replacement after a CAN identifier edit |
| [CanLatestValueQueue_1.test](module/CanLatestValueQueue_1.test) | gpt-6.1-terra | Regression | 0 | 2 | 0 | At packet capacity seven a latest-value queue accepts a second generation of seven mixed CAN arbitration keys and refuses an eighth extended identifier. |
| [CanReceiverClockGroups_1.test](module/CanReceiverClockGroups_1.test) | gpt-6.2-sol | Regression | 0 | 2 | 0 | On one bus with three interleaved timing configurations, matching MACs report both identifiers from the PHY, nominally mismatched MACs report neither and data-rate mismatched MACs report only the Classical identifier. |
| [FlexRayApplicationEvents_1.test](module/FlexRayApplicationEvents_1.test) | Baseline | Regression | 0 | 5 | 0 | All selected AB pairs after integration arrive exactly once |
| [FlexRayApplicationMessageIdentity_1.test](module/FlexRayApplicationMessageIdentity_1.test) | gpt-6.2-sol | Regression | 0 | 4 | 0 | Sequence overflow at maximum plus one |
| [FlexRayBufferRecording_1.test](module/FlexRayBufferRecording_1.test) | Baseline | Regression | 0 | 2 | 0 | Complete buffer TSV sequence |
| [FlexRayFaultLinkConfiguration_1.test](module/FlexRayFaultLinkConfiguration_1.test) | Baseline | Regression | 0 | 5 | 0 | Low leaves corruption armed and a later arm replaces its predecessor |
| [FlexRayInvalidConfiguration_1.test](module/FlexRayInvalidConfiguration_1.test) | Baseline | Mixed | 2 | 2 | 0 | Odd cycle maximum at 62 and 63 |
| [FlexRayLatestValueReception_1.test](module/FlexRayLatestValueReception_1.test) | gpt-6.2-sol | Regression | 0 | 6 | 0 | One missing redundant copy still allows delivery |
| [FlexRayMultiStreamTraffic_1.test](module/FlexRayMultiStreamTraffic_1.test) | Baseline | Regression | 0 | 4 | 0 | Static periodic releases, redundant equality and reset |
| [FlexRaySporadicTraffic_1.test](module/FlexRaySporadicTraffic_1.test) | Baseline | Regression | 0 | 4 | 0 | Seeded sporadic timing and periodic coexistence |
| [FlexRayStarBranchState_1.test](module/FlexRayStarBranchState_1.test) | Baseline | Regression | 0 | 2 | 0 | Sleeping and busy command handling and strict XML |
| [FlexRayWireRecording_1.test](module/FlexRayWireRecording_1.test) | Baseline | Regression | 0 | 3 | 0 | Recording a PHY requires node status |
| [Ieee80211RadioRemoval_1.test](module/Ieee80211RadioRemoval_1.test) | Baseline | Regression | 0 | 1 | 0 | ERP broadcast survives removal of the transmitter |
| [PacketExchangeCanvasVisualizer_1.test](module/PacketExchangeCanvasVisualizer_1.test) | gpt-6.2-sol | Regression | 0 | 2 | 0 | Two roadside submissions carry matching bytes. The vehicle and receiver each signal one acceptance and the relay signals forwarding without acceptance. |
| [PacketExchangeCanvasVisualizer_2.test](module/PacketExchangeCanvasVisualizer_2.test) | Baseline | Regression | 0 | 4 | 0 | Both layers ignore the background packet |
| [PlcaBeaconRecovery.test](module/PlcaBeaconRecovery.test) | gpt-6.2-sol | Regression | 0 | 1 | 0 | One participant skips its transmit opportunity after losing one whole beacon and resumes after the next beacon |
| [PlcaResync.test](module/PlcaResync.test) | gpt-6.2-sol | Mixed | 2 | 1 | 0 | Unconfirmed carrier triggers RESYNC within the invalid beacon interval and a timely BEACON prevents that transition |
| [PlcaShortOpportunity.test](module/PlcaShortOpportunity.test) | gpt-6.2-sol | Regression | 0 | 2 | 0 | Nominal invalid-beacon expiry permits an earlier COMMIT and DATA start while suppressing starts at and after the deadline |
| [PlcaStatus.test](module/PlcaStatus.test) | gpt-6.2-sol | Mixed | 1 | 1 | 0 | Report active status at scripted coordinator SEND_BEACON entry and retain it across recovery when transmission resumes before nominal expiry |
| [SomeIpTpUdp.test](module/SomeIpTpUdp.test) | gpt-6.2-sol | Supported | 2 | 0 | 0 | Deliver explicitly segmented responses in order across UDP at nine sizes from 1391 through 2785 bytes |
| [TsnEthernetStreamRecovery.test](module/TsnEthernetStreamRecovery.test) | gpt-6.2-sol | Mixed | 2 | 1 | 0 | Recognize the R-tag EtherType in complete Ethernet MAC frames and extract the 16-bit sequence |
| [TsnIndividualRecovery.test](module/TsnIndividualRecovery.test) | gpt-6.2-sol | Supported | 3 | 0 | 0 | Numbered duplicate discards reload the Individual vector recovery timer and expiry allows the next repeated number to pass |
| [TsnRegistration29.test](module/TsnRegistration29.test) | gpt-6.1-terra | Regression | 0 | 1 | 0 | Multicast forwarding table readback and VLAN isolation |
| [TsnTaggedRecovery.test](module/TsnTaggedRecovery.test) | gpt-6.2-sol | Mixed | 2 | 1 | 0 | The R-tag decoder extracts the 16-bit sequence into recovery metadata and leaves the payload intact for the supplied post-TPID headers |
| [WireJunctionTransmissionTracking_1.test](module/WireJunctionTransmissionTracking_1.test) | Baseline | Regression | 0 | 2 | 0 | Sequential traffic leaves one tracked transmission per tap after each callback |
| [can_lifecycle.test](module/can_lifecycle.test) | Baseline | Regression | 0 | 1 | 0 | Sender lifecycle changes deliveries |
| [can_pcap_socketcan.test](module/can_pcap_socketcan.test) | Baseline | Regression | 0 | 5 | 0 | Recorder emits six complete records with link type 227 |
| [j1939_single_frame.test](module/j1939_single_frame.test) | Baseline | Regression | 0 | 1 | 0 | Synthetic PDU1 and PDU2 routing |
| [uds_read_data.test](module/uds_read_data.test) | Baseline | Regression | 0 | 2 | 0 | Configured DID read traverses both MACs |
| [uds_unknown_did.test](module/uds_unknown_did.test) | Baseline | Regression | 0 | 2 | 0 | Mismatched DID triggers a negative exchange |

### `tests/protocol/can`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [Iso11898AcceptanceFilter.test](protocol/can/Iso11898AcceptanceFilter.test) | Baseline | Mixed | 1 | 1 | 0 | Filtering leaves acknowledgements enabled |
| [Iso11898Arbitration.test](protocol/can/Iso11898Arbitration.test) | Baseline | Mixed | 4 | 1 | 0 | Three simultaneous bidders win in priority order without a MAC drop |
| [Iso11898ArbitrationBoundaries.test](protocol/can/Iso11898ArbitrationBoundaries.test) | gpt-6.2-sol | Mixed | 6 | 1 | 0 | A Classical base data frame wins over an FD base data frame with the same 11-bit identifier at FDF in the XL-capable digital contest. |
| [Iso11898ArbitrationNoAck.test](protocol/can/Iso11898ArbitrationNoAck.test) | Baseline | Supported | 2 | 0 | 0 | Both transmitters receive detector ACK error indications and reach TEC 8 |
| [Iso11898ArbitrationPropagation.test](protocol/can/Iso11898ArbitrationPropagation.test) | gpt-6.2-sol | Mixed | 2 | 3 | 0 | The lower identifier starts the winning Classical base frame in both simultaneous contests. The bids first differ at the last identifier bit. |
| [Iso11898ArbitrationTie.test](protocol/can/Iso11898ArbitrationTie.test) | Baseline | Mixed | 2 | 7 | 0 | B itself detects a bit error at the first differing bit and starts the flag in each collision |
| [Iso11898BitTimingModel.test](protocol/can/Iso11898BitTimingModel.test) | Baseline | Mixed | 1 | 4 | 0 | BRS switches at the sample point |
| [Iso11898BitTimingViolations.test](protocol/can/Iso11898BitTimingViolations.test) | Baseline | Regression | 0 | 3 | 0 | Long link produces modeled bit error and TEC 8, REC 1 |
| [Iso11898BusOffRecovery.test](protocol/can/Iso11898BusOffRecovery.test) | Baseline | Mixed | 2 | 1 | 0 | Scheduled errors drive passive at TEC 128 and bus-off at 256 |
| [Iso11898CanAppFeatures.test](protocol/can/Iso11898CanAppFeatures.test) | Baseline | Mixed | 1 | 6 | 0 | Remote reply matches ID and DLC |
| [Iso11898CanFdBrs.test](protocol/can/Iso11898CanFdBrs.test) | gpt-6.2-sol | Mixed | 1 | 3 | 0 | Sample intervals straddle BRS and CRC delimiter on the sampled link |
| [Iso11898CanFdDlcAndEsi.test](protocol/can/Iso11898CanFdDlcAndEsi.test) | Baseline | Mixed | 1 | 1 | 0 | FD length codes for 24, 48 and 12 bytes |
| [Iso11898CanXlPayload.test](protocol/can/Iso11898CanXlPayload.test) | Baseline | Mixed | 1 | 2 | 0 | Maximum XL length and control field transfer |
| [Iso11898CanXlPriorityAndVcid.test](protocol/can/Iso11898CanXlPriorityAndVcid.test) | Baseline | Mixed | 1 | 2 | 0 | Same-ID Classical, FD and XL priority |
| [Iso11898ClassicFormError.test](protocol/can/Iso11898ClassicFormError.test) | Baseline | Mixed | 1 | 2 | 0 | Failed FD exchange raises TEC and REC |
| [Iso11898ClassicalAckTiming.test](protocol/can/Iso11898ClassicalAckTiming.test) | Baseline | Mixed | 1 | 2 | 0 | Recessive sample causes an ACK error |
| [Iso11898ClassicalCanExchange.test](protocol/can/Iso11898ClassicalCanExchange.test) | Baseline | Regression | 0 | 2 | 0 | Unstuffed Classical receiver validation delays |
| [Iso11898CoWinnerAckTiming.test](protocol/can/Iso11898CoWinnerAckTiming.test) | Baseline | Regression | 0 | 4 | 0 | Aggregate Classical and timed Classical and FD co-winners complete |
| [Iso11898CoWinnerTransmitterDelay.test](protocol/can/Iso11898CoWinnerTransmitterDelay.test) | Baseline | Regression | 0 | 5 | 0 | Independent sample offsets per co-winner |
| [Iso11898ControllerDecisions.test](protocol/can/Iso11898ControllerDecisions.test) | Baseline | Regression | 0 | 2 | 0 | Local controller decisions govern withdrawal, collision response, timing, PCRC and active flags |
| [Iso11898ControllerModes.test](protocol/can/Iso11898ControllerModes.test) | Baseline | Mixed | 4 | 4 | 0 | Restricted node receives and acknowledges but holds a local request |
| [Iso11898CounterPolarity.test](protocol/can/Iso11898CounterPolarity.test) | Baseline | Supported | 2 | 0 | 0 | The arbitration exception applies to a recessive stuff bit read dominant |
| [Iso11898DataPhaseSampling.test](protocol/can/Iso11898DataPhaseSampling.test) | Baseline | Regression | 0 | 4 | 0 | Small mismatches and a matched FD control allow delivery |
| [Iso11898DlcService.test](protocol/can/Iso11898DlcService.test) | gpt-6.2-sol | Mixed | 1 | 1 | 0 | Carry eight bytes for Classical DLC 8 through 15 in base and extended data frames |
| [Iso11898ErrorAndOverloadFrames.test](protocol/can/Iso11898ErrorAndOverloadFrames.test) | Baseline | Supported | 3 | 0 | 0 | Lone sender progresses to passive |
| [Iso11898ErrorConfinement.test](protocol/can/Iso11898ErrorConfinement.test) | Baseline | Mixed | 3 | 1 | 0 | TEC crosses the passive threshold and returns to 127 while REC rises to 16 then falls |
| [Iso11898ExtendedFormatArbitration.test](protocol/can/Iso11898ExtendedFormatArbitration.test) | gpt-6.2-sol | Mixed | 2 | 1 | 0 | Classical CEFF precedes same-ID FEFF at the FDF comparison |
| [Iso11898FaultInjection.test](protocol/can/Iso11898FaultInjection.test) | gpt-6.2-sol | Mixed | 10 | 21 | 0 | Bad Classical CRC suppresses ACK and triggers the receiver at the first EOF bit |
| [Iso11898FdAckTiming.test](protocol/can/Iso11898FdAckTiming.test) | Baseline | Mixed | 4 | 1 | 0 | FD accepts one or two recessive CRC delimiter bits |
| [Iso11898FdCrcFeedback.test](protocol/can/Iso11898FdCrcFeedback.test) | gpt-6.2-sol | Mixed | 1 | 4 | 0 | FD transmitter reacts to a final CRC sequence bit discrepancy at the following primary CRC delimiter sample |
| [Iso11898FdFrameValidity.test](protocol/can/Iso11898FdFrameValidity.test) | gpt-6.2-sol | Supported | 2 | 0 | 0 | For clean FBFF and FEFF with BRS set the receiving MAC reports one frame for each of the sixteen legal DLC and payload size pairs |
| [Iso11898FdSecondarySampleBoundary.test](protocol/can/Iso11898FdSecondarySampleBoundary.test) | gpt-6.2-sol | Mixed | 1 | 2 | 0 | FD transmitter reacts to its secondary-sample discrepancy at the following primary sample |
| [Iso11898ListenOnlyCrc.test](protocol/can/Iso11898ListenOnlyCrc.test) | gpt-6.2-sol | Mixed | 1 | 1 | 0 | A listen-only receiver neither requests an active error flag for the corrupted frame nor contributes to ACK on the clean frame |
| [Iso11898LocalArbitration.test](protocol/can/Iso11898LocalArbitration.test) | gpt-6.2-sol | Mixed | 1 | 2 | 0 | In two simultaneous Classical base contests the recessive bidder loses at its local dominant sample and the lower identifier wins on either port. |
| [Iso11898LocalArbitrationFormats.test](protocol/can/Iso11898LocalArbitrationFormats.test) | gpt-6.2-sol | Mixed | 2 | 1 | 0 | Simultaneous Classical extended data bids that differ only at the last identifier bit resolve at that bit on a 50 m link. |
| [Iso11898LocalArbitrationLifecycle.test](protocol/can/Iso11898LocalArbitrationLifecycle.test) | gpt-6.2-sol | Regression | 0 | 3 | 0 | Two identical Classical base frames tie through IDE when IDE completes a run of five dominant bits. |
| [Iso11898MalformedFrameAck.test](protocol/can/Iso11898MalformedFrameAck.test) | Baseline | Mixed | 4 | 2 | 0 | Receiver receives dynamic stuff detector indication |
| [Iso11898MixedGenerationAndAck.test](protocol/can/Iso11898MixedGenerationAndAck.test) | Baseline | Mixed | 3 | 1 | 0 | No eligible XL acknowledger produces ACK failure |
| [Iso11898NominalSampling.test](protocol/can/Iso11898NominalSampling.test) | Baseline | Mixed | 1 | 2 | 0 | Receiver originates the active error flag |
| [Iso11898PassiveErrorAndOverload.test](protocol/can/Iso11898PassiveErrorAndOverload.test) | Baseline | Regression | 0 | 3 | 0 | Passive receiver’s local error allows a peer to validate |
| [Iso11898PassiveTransitionsAndEsi.test](protocol/can/Iso11898PassiveTransitionsAndEsi.test) | gpt-6.2-sol | Mixed | 4 | 1 | 0 | The FBFF sender becomes error-passive at TEC 128 and returns to error-active when a successful retry reduces TEC to 127. |
| [Iso11898QueueingAndLoopback.test](protocol/can/Iso11898QueueingAndLoopback.test) | gpt-6.2-sol | Mixed | 1 | 6 | 0 | One-shot mode still permits re-arbitration |
| [Iso11898RateSwitchEdges.test](protocol/can/Iso11898RateSwitchEdges.test) | Baseline | Supported | 1 | 0 | 0 | FD samples before and through BRS and CRC delimiter |
| [Iso11898ReceiverClocks.test](protocol/can/Iso11898ReceiverClocks.test) | gpt-6.2-sol | Regression | 0 | 1 | 0 | Distinguish a clock mismatch at either of two listen-only monitors while the active CAN peer receives and acknowledges |
| [Iso11898ReceiverTrailerSampling.test](protocol/can/Iso11898ReceiverTrailerSampling.test) | Baseline | Mixed | 4 | 2 | 0 | Dominant Classical ACK delimiter causes form error |
| [Iso11898RemoteArbitration.test](protocol/can/Iso11898RemoteArbitration.test) | gpt-6.2-sol | Supported | 2 | 0 | 0 | For matching CBFF identifiers the data frame defeats the remote frame at RTR |
| [Iso11898SaturatedBusOffRecovery.test](protocol/can/Iso11898SaturatedBusOffRecovery.test) | Baseline | Mixed | 2 | 1 | 0 | A reports error-passive at TEC 128 and bus-off at TEC 256 |
| [Iso11898SuspendAndExceptions.test](protocol/can/Iso11898SuspendAndExceptions.test) | gpt-6.2-sol | Mixed | 5 | 8 | 0 | A enters passive at TEC 128 and reaches 136 on the seventeenth scheduled error |
| [Iso11898TransmitterDelayCompensation.test](protocol/can/Iso11898TransmitterDelayCompensation.test) | Baseline | Mixed | 3 | 4 | 0 | Bit comparison occurs at SSP and reaction at the following sample point |
| [Iso11898XlAckTiming.test](protocol/can/Iso11898XlAckTiming.test) | Baseline | Mixed | 3 | 3 | 0 | Receiver samples DAS including AH2 before acknowledging |
| [Iso11898XlBerSweep.test](protocol/can/Iso11898XlBerSweep.test) | gpt-6.2-sol | Regression | 0 | 4 | 0 | CAN XL data error law across payload lengths and held-out rates |
| [Iso11898XlResXlException.test](protocol/can/Iso11898XlResXlException.test) | Baseline | Mixed | 2 | 1 | 0 | Exception-enabled peer re-integrates without REC change |
| [Iso11898XlSwitchArbitration.test](protocol/can/Iso11898XlSwitchArbitration.test) | gpt-6.2-sol | Supported | 3 | 0 | 0 | An XL frame with identifier 0x555 wins over a simultaneously offered Classical base frame with identifier 0x556 |

### `tests/protocol/flexray`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [FlexRayActiveStarCluster.test](protocol/flexray/FlexRayActiveStarCluster.test) | Baseline | Mixed | 1 | 1 | 0 | Integrator observes the required startup pairs |
| [FlexRayActiveStarCollisionLevel.test](protocol/flexray/FlexRayActiveStarCollisionLevel.test) | Baseline | Supported | 1 | 0 | 0 | Combined low persists through qualification |
| [FlexRayActiveStarContention.test](protocol/flexray/FlexRayActiveStarContention.test) | Baseline | Regression | 0 | 3 | 0 | Late contender is ignored and simultaneous contributors persist to last release |
| [FlexRayActiveStarForwarding.test](protocol/flexray/FlexRayActiveStarForwarding.test) | Baseline | Regression | 0 | 1 | 0 | Disabled branch is isolated and enabled peers receive without reflection |
| [FlexRayActiveStarFrameDuringWakeupIdle.test](protocol/flexray/FlexRayActiveStarFrameDuringWakeupIdle.test) | Baseline | Regression | 0 | 1 | 0 | Interruption during wakeup idle prevents detection |
| [FlexRayActiveStarOverrun.test](protocol/flexray/FlexRayActiveStarOverrun.test) | Baseline | Regression | 0 | 2 | 0 | Star-connected sender aborts a late dynamic transmission |
| [FlexRayActiveStarRuntimeIsolation.test](protocol/flexray/FlexRayActiveStarRuntimeIsolation.test) | Baseline | Regression | 0 | 2 | 0 | Busy no-op and quiescent changes emit only two events |
| [FlexRayActiveStarWakeup.test](protocol/flexray/FlexRayActiveStarWakeup.test) | Baseline | Mixed | 2 | 1 | 0 | Single symbol fails and a full pattern wakes the star |
| [FlexRayActiveStarWakeupInFlight.test](protocol/flexray/FlexRayActiveStarWakeupInFlight.test) | gpt-6.2-sol | Regression | 0 | 2 | 0 | Wake during transmission forwards the remaining suffix |
| [FlexRayBufferOutcomes.test](protocol/flexray/FlexRayBufferOutcomes.test) | Baseline | Regression | 0 | 4 | 0 | Write rejection reasons and unwritten null behavior |
| [FlexRayConfiguredHeaderCrc.test](protocol/flexray/FlexRayConfiguredHeaderCrc.test) | Baseline | Supported | 2 | 0 | 0 | Configured bad header CRC is transmitted with correct frame CRC |
| [FlexRayDigitalBitCorruption.test](protocol/flexray/FlexRayDigitalBitCorruption.test) | Baseline | Regression | 0 | 4 | 0 | Fault link flips exactly the selected bits |
| [FlexRayDigitalLinkOmission.test](protocol/flexray/FlexRayDigitalLinkOmission.test) | Baseline | Regression | 0 | 4 | 0 | Enabled path preserves the observed forward stream |
| [FlexRayDynamicAlreadyBusy.test](protocol/flexray/FlexRayDynamicAlreadyBusy.test) | Baseline | Supported | 1 | 0 | 0 | Activity spanning segment start delays slot 87 |
| [FlexRayDynamicCutoff.test](protocol/flexray/FlexRayDynamicCutoff.test) | Baseline | Mixed | 2 | 1 | 0 | DTS before cutoff allows completion |
| [FlexRayDynamicDualChannel.test](protocol/flexray/FlexRayDynamicDualChannel.test) | gpt-6.2-sol | Mixed | 1 | 1 | 0 | Slot 87 advances independently when slot 86 is occupied on A |
| [FlexRayDynamicFinalMinislot.test](protocol/flexray/FlexRayDynamicFinalMinislot.test) | Baseline | Mixed | 1 | 1 | 0 | Minislot 218 blocks even an eligible assignment |
| [FlexRayDynamicFrameAfterNoise.test](protocol/flexray/FlexRayDynamicFrameAfterNoise.test) | Baseline | Supported | 1 | 0 | 0 | Second activity after short noise restores slot 87 |
| [FlexRayDynamicFrameValidation.test](protocol/flexray/FlexRayDynamicFrameValidation.test) | Baseline | Supported | 2 | 0 | 0 | Dynamic null, sync and startup flags independently preclude acceptance |
| [FlexRayDynamicLatestTx.test](protocol/flexray/FlexRayDynamicLatestTx.test) | Baseline | Supported | 1 | 0 | 0 | Latest transmission minislot is inclusive |
| [FlexRayDynamicMinislots.test](protocol/flexray/FlexRayDynamicMinislots.test) | Baseline | Supported | 2 | 0 | 0 | Occupied slot moves the next transmission |
| [FlexRayDynamicNoiseRecovery.test](protocol/flexray/FlexRayDynamicNoiseRecovery.test) | Baseline | Supported | 2 | 0 | 0 | Long pulse determines slot length by potential idle |
| [FlexRayDynamicOverrun.test](protocol/flexray/FlexRayDynamicOverrun.test) | Baseline | Mixed | 1 | 2 | 0 | Abort before FES at the last allowed action point |
| [FlexRayDynamicSegmentOffset.test](protocol/flexray/FlexRayDynamicSegmentOffset.test) | Baseline | Supported | 1 | 0 | 0 | Different action offsets add one macrotick |
| [FlexRayDynamicSlotRollover.test](protocol/flexray/FlexRayDynamicSlotRollover.test) | Baseline | Supported | 1 | 0 | 0 | Slot counter reports zero after 2047 until static restart |
| [FlexRayFrameValidation.test](protocol/flexray/FlexRayFrameValidation.test) | Baseline | Mixed | 2 | 1 | 0 | Valid and reserved-bit frames pass while a bad frame CRC fails |
| [FlexRayMacroticksAcrossChannelLoss.test](protocol/flexray/FlexRayMacroticksAcrossChannelLoss.test) | gpt-6.2-sol | Mixed | 1 | 1 | 0 | An alternating A/B outage leaves a valid offset in each cycle while rate correction waits for a same-channel pair |
| [FlexRayMultiSyncPassiveRecovery.test](protocol/flexray/FlexRayMultiSyncPassiveRecovery.test) | gpt-6.2-sol | Mixed | 4 | 1 | 0 | Calculate offset across three distinct received sync IDs, including while passive |
| [FlexRayNormalCorrectionResult.test](protocol/flexray/FlexRayNormalCorrectionResult.test) | Baseline | Supported | 3 | 0 | 0 | Even-cycle bounds preserve missing counts |
| [FlexRayNormalPassiveRecovery.test](protocol/flexray/FlexRayNormalPassiveRecovery.test) | Baseline | Mixed | 8 | 2 | 0 | Zero disables recovery |
| [FlexRayPassiveClockMeasurement.test](protocol/flexray/FlexRayPassiveClockMeasurement.test) | Baseline | Mixed | 2 | 1 | 0 | Local zero participates only while active |
| [FlexRayScriptedDrift.test](protocol/flexray/FlexRayScriptedDrift.test) | Baseline | Regression | 0 | 3 | 0 | Idle timing fixture with positive controls |
| [FlexRayStartupAcceptanceLimits.test](protocol/flexray/FlexRayStartupAcceptanceLimits.test) | gpt-6.2-sol | Mixed | 3 | 1 | 0 | Measure signed synchronization deviations from the compensated receive reference and the receiver action point |
| [FlexRayStaticActionPoint.test](protocol/flexray/FlexRayStaticActionPoint.test) | Baseline | Mixed | 2 | 1 | 0 | Assembly precedes transmission and respects cycle wrap |
| [FlexRayStaticDualChannel.test](protocol/flexray/FlexRayStaticDualChannel.test) | gpt-6.2-sol | Mixed | 2 | 2 | 0 | Independent static assignments on A and B |
| [FlexRayStaticNullFrame.test](protocol/flexray/FlexRayStaticNullFrame.test) | Baseline | Supported | 2 | 0 | 0 | Assigned empty static buffer sends zero-filled null |
| [FlexRayStaticSingleShot.test](protocol/flexray/FlexRayStaticSingleShot.test) | Baseline | Regression | 0 | 3 | 0 | Single-shot lifecycle reports the intended event order |
| [FlexRaySyncBounds.test](protocol/flexray/FlexRaySyncBounds.test) | Baseline | Mixed | 1 | 1 | 0 | Exceeded offset halts A or clips and degrades B |
| [FlexRaySyncCorrection.test](protocol/flexray/FlexRaySyncCorrection.test) | Baseline | Regression | 0 | 2 | 0 | Faster clock emits a shorter frame |
| [FlexRaySyncCrossChannelContentError.test](protocol/flexray/FlexRaySyncCrossChannelContentError.test) | Baseline | Supported | 2 | 0 | 0 | Opposite-channel content error excludes the ID from sync only |
| [FlexRaySyncDriftConvergence.test](protocol/flexray/FlexRaySyncDriftConvergence.test) | gpt-6.2-sol | Mixed | 1 | 1 | 0 | Recalculate valid receiver rate and offset from two live sync IDs across changing drift |
| [FlexRaySyncLoss.test](protocol/flexray/FlexRaySyncLoss.test) | Baseline | Supported | 1 | 0 | 0 | Missing remote terms cause passive reception and later halt |
| [FlexRaySyncOffsetBoundary.test](protocol/flexray/FlexRaySyncOffsetBoundary.test) | Baseline | Regression | 0 | 1 | 0 | Odd offset changes macrotick and cycle boundaries |
| [FlexRaySyncRateDynamics.test](protocol/flexray/FlexRaySyncRateDynamics.test) | gpt-6.2-sol | Mixed | 2 | 1 | 0 | Dual-channel rate averages signed same-slot differences and retains rate without a pair |
| [FlexRaySyncRateMidpoint.test](protocol/flexray/FlexRaySyncRateMidpoint.test) | gpt-6.2-sol | Mixed | 2 | 1 | 0 | Eight sync IDs supply the trimmed offset midpoint |
| [FlexRaySyncRatePairing.test](protocol/flexray/FlexRaySyncRatePairing.test) | Baseline | Supported | 2 | 0 | 0 | Same-channel pairs accumulate damped rate |
| [FlexRaySyncThroughChannelOutage.test](protocol/flexray/FlexRaySyncThroughChannelOutage.test) | gpt-6.2-sol | Mixed | 3 | 1 | 0 | The offset matches the minimum reported deviation in the observed cycles and reports a missing term during full sync loss |
| [FlexRayTtdColdstart.test](protocol/flexray/FlexRayTtdColdstart.test) | Baseline | Regression | 0 | 2 | 0 | Accelerated TT-D startup gates ordinary traffic |
| [FlexRayTtdColdstartAbort.test](protocol/flexray/FlexRayTtdColdstartAbort.test) | Baseline | Regression | 0 | 2 | 0 | Header abort precedes truncated body completion |
| [FlexRayTtdColdstartAbortLongListen.test](protocol/flexray/FlexRayTtdColdstartAbortLongListen.test) | Baseline | Supported | 2 | 0 | 0 | A correct header aborts collision resolution before the truncated transmission ends |
| [FlexRayTtdColdstartBusyChannel.test](protocol/flexray/FlexRayTtdColdstartBusyChannel.test) | Baseline | Regression | 0 | 1 | 0 | Each isolated controller waits for its own bus |
| [FlexRayTtdColdstartBusyChannelLongListen.test](protocol/flexray/FlexRayTtdColdstartBusyChannelLongListen.test) | Baseline | Supported | 1 | 0 | 0 | Single-channel coldstart waits for attached-channel idle |
| [FlexRayTtdColdstartCasAtIdle.test](protocol/flexray/FlexRayTtdColdstartCasAtIdle.test) | Baseline | Regression | 0 | 1 | 0 | Incoming CAS resets accelerated quiet interval |
| [FlexRayTtdColdstartCasAtIdleLongListen.test](protocol/flexray/FlexRayTtdColdstartCasAtIdleLongListen.test) | Baseline | Supported | 1 | 0 | 0 | CAS spanning the noise deadline restarts listening |
| [FlexRayTtdColdstartInsufficientPeers.test](protocol/flexray/FlexRayTtdColdstartInsufficientPeers.test) | Baseline | Regression | 0 | 2 | 0 | Silent peer forces a gap and retry |
| [FlexRayTtdColdstartInsufficientPeersLongListen.test](protocol/flexray/FlexRayTtdColdstartInsufficientPeersLongListen.test) | Baseline | Supported | 2 | 0 | 0 | No peer causes one gap then attempt exhaustion |
| [FlexRayTtdColdstartLongListen.test](protocol/flexray/FlexRayTtdColdstartLongListen.test) | Baseline | Supported | 3 | 0 | 0 | TT-D startup reaches active with current correction status |
| [FlexRayTtdColdstartNoiseAtIdleLongListen.test](protocol/flexray/FlexRayTtdColdstartNoiseAtIdleLongListen.test) | Baseline | Supported | 1 | 0 | 0 | Short noise crossing expiry releases at idle |
| [FlexRayTtdColdstartOneIdleChannel.test](protocol/flexray/FlexRayTtdColdstartOneIdleChannel.test) | Baseline | Regression | 0 | 1 | 0 | B transmits at accelerated noise expiry |
| [FlexRayTtdColdstartOneIdleChannelLongListen.test](protocol/flexray/FlexRayTtdColdstartOneIdleChannelLongListen.test) | Baseline | Supported | 1 | 0 | 0 | One idle attached channel permits coldstart |
| [FlexRayTtdColdstartQuietRestartBoundary.test](protocol/flexray/FlexRayTtdColdstartQuietRestartBoundary.test) | gpt-6.2-sol | Mixed | 1 | 1 | 0 | Coldstart listen restarts its quiet timer at idle and preserves its noise deadline after a short low |
| [FlexRayTtdLateIntegration.test](protocol/flexray/FlexRayTtdLateIntegration.test) | Baseline | Supported | 3 | 0 | 0 | Repeated ID on both channels counts as one |
| [FlexRayTtdLateIntegrationBoundary.test](protocol/flexray/FlexRayTtdLateIntegrationBoundary.test) | Baseline | Supported | 1 | 0 | 0 | Dual copies plus a second identity straddle the inclusive limit |
| [FlexRayTtdLateIntegrationBoundaryB.test](protocol/flexray/FlexRayTtdLateIntegrationBoundaryB.test) | Baseline | Supported | 1 | 0 | 0 | B-only initial identity allows an A-only second identity at the limit |
| [FlexRayTtdLifecycle.test](protocol/flexray/FlexRayTtdLifecycle.test) | Baseline | Regression | 0 | 2 | 0 | Restart requires a fresh grid and payload |
| [FlexRayTtdPartialWakeup.test](protocol/flexray/FlexRayTtdPartialWakeup.test) | Baseline | Regression | 0 | 1 | 0 | Sleeping B retains both pending messages |
| [FlexRayTtdSimultaneousColdstart.test](protocol/flexray/FlexRayTtdSimultaneousColdstart.test) | Baseline | Supported | 2 | 0 | 0 | Simultaneous CAS resolves on the leader header |
| [FlexRayTtdStartupChannelSelection.test](protocol/flexray/FlexRayTtdStartupChannelSelection.test) | gpt-6.2-sol | Supported | 2 | 0 | 0 | The earlier odd prefix selects the provisional grid on either channel |
| [FlexRayWakeupFrameDuringIdle.test](protocol/flexray/FlexRayWakeupFrameDuringIdle.test) | Baseline | Regression | 0 | 1 | 0 | Frame interrupts idle qualification |
| [FlexRayWakeupHeader.test](protocol/flexray/FlexRayWakeupHeader.test) | Baseline | Regression | 0 | 2 | 0 | Listen recognizes only a valid header before truncation |
| [FlexRayWakeupHeaderLongListen.test](protocol/flexray/FlexRayWakeupHeaderLongListen.test) | Baseline | Mixed | 4 | 1 | 0 | With B selected a valid header on A or B ends wakeup listen |
| [FlexRayWakeupListenInterrupted.test](protocol/flexray/FlexRayWakeupListenInterrupted.test) | Baseline | Regression | 0 | 2 | 0 | Brief activity restarts accelerated wakeup listen |
| [FlexRayWakeupListenInterruptedLongListen.test](protocol/flexray/FlexRayWakeupListenInterruptedLongListen.test) | Baseline | Supported | 2 | 0 | 0 | Short activity restarts wakeup listening |
| [FlexRayWakeupPattern.test](protocol/flexray/FlexRayWakeupPattern.test) | Baseline | Regression | 0 | 3 | 0 | B-only pattern wakes the remote driver |
| [FlexRayWakeupRejection.test](protocol/flexray/FlexRayWakeupRejection.test) | Baseline | Regression | 0 | 2 | 0 | Awake listen also discriminates spacing |
| [FlexRayWakeupWithoutHost.test](protocol/flexray/FlexRayWakeupWithoutHost.test) | Baseline | Regression | 0 | 1 | 0 | Hostless wakeup does not start the controller |
| [FlexRayWireObservation.test](protocol/flexray/FlexRayWireObservation.test) | Baseline | Regression | 0 | 2 | 0 | Passive wire interval identities and shortening |

### `tests/protocol/isotp`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [CanTpMixedPadding.test](protocol/isotp/CanTpMixedPadding.test) | gpt-6.2-sol | Supported | 3 | 0 | 0 | Select mixed SF and FF reception by address extension and return that extension in CTS |
| [DiagnosticConfirmations.test](protocol/isotp/DiagnosticConfirmations.test) | gpt-6.2-sol | Regression | 0 | 1 | 0 | One unconfirmed data frame and terminal indication for a scripted diagnostic route |
| [ExtendedFlowStatus.test](protocol/isotp/ExtendedFlowStatus.test) | gpt-6.2-sol | Mixed | 1 | 1 | 0 | First byte of extended Flow Control for the configured return target |
| [Iso15765CanFdAndAddressing.test](protocol/isotp/Iso15765CanFdAndAddressing.test) | Baseline | Unresolved | 1 | 1 | 1 | Does extended addressing require the target in the first CAN data byte? |
| [Iso15765ExtendedReply.test](protocol/isotp/Iso15765ExtendedReply.test) | gpt-6.2-sol | Regression | 0 | 2 | 0 | Extended addressing sends CTS to the configured return target |
| [Iso15765FlowControlAndTimers.test](protocol/isotp/Iso15765FlowControlAndTimers.test) | Baseline | Mixed | 5 | 3 | 0 | Exceeding the receiver buffer by one byte produces overflow and stops further segmented transmission |
| [Iso15765InternalLoopback.test](protocol/isotp/Iso15765InternalLoopback.test) | Baseline | Regression | 0 | 4 | 0 | Internal loopback leaves the bus silent and a normal sender activates the observers |
| [Iso15765SfLengths.test](protocol/isotp/Iso15765SfLengths.test) | gpt-6.2-sol | Supported | 2 | 0 | 0 | Classical Single Frame lengths with padding or optimization |
| [Iso15765SingleAndMultiFrame.test](protocol/isotp/Iso15765SingleAndMultiFrame.test) | gpt-6.2-sol | Unresolved | 8 | 6 | 1 | Which filler values does the applicable padding profile permit? |
| [Iso15765Timeouts.test](protocol/isotp/Iso15765Timeouts.test) | Baseline | Mixed | 3 | 3 | 0 | The sender flow-control timer starts at FF confirmation and reaches its configured one-second lower bound without a grant |
| [Iso15765WrongSequence.test](protocol/isotp/Iso15765WrongSequence.test) | gpt-6.2-sol | Regression | 0 | 1 | 0 | Reject a skipped or repeated consecutive frame and accept a fresh segmented message |
| [IsoTpLinkLengths.test](protocol/isotp/IsoTpLinkLengths.test) | gpt-6.2-sol | Regression | 0 | 4 | 0 | Malformed FFs during reassembly |
| [IsoTpPciAndTiming.test](protocol/isotp/IsoTpPciAndTiming.test) | gpt-6.2-sol | Regression | 0 | 3 | 0 | Compact and escaped First Frame lengths at 4095 and 4096 bytes |
| [IsoTpWaitLimit.test](protocol/isotp/IsoTpWaitLimit.test) | gpt-6.2-sol | Regression | 0 | 1 | 0 | Apply sender WAIT budgets of zero and two to five WAIT and CTS sequences for a 16-byte Classical CAN transfer |
| [IsoTpWaitRestart.test](protocol/isotp/IsoTpWaitRestart.test) | gpt-6.2-sol | Regression | 0 | 1 | 0 | Distinguish WAIT limits of one and three on two successive 16-byte Classical CAN transfers per run |

### `tests/protocol/itsg5`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [BtpDemultiplexing.test](protocol/itsg5/BtpDemultiplexing.test) | Baseline | Mixed | 2 | 4 | 0 | BTP-A and BTP-B header order and values over SHB |
| [CamCongestionFeedback.test](protocol/itsg5/CamCongestionFeedback.test) | Baseline | Regression | 0 | 2 | 0 | Adapt vehicle generation to injected global congestion across both profiles |
| [CamDissemination.test](protocol/itsg5/CamDissemination.test) | Baseline | Mixed | 6 | 4 | 0 | Timestamp a vehicle CAM at position sampling |
| [DenmDissemination.test](protocol/itsg5/DenmDissemination.test) | Baseline | Mixed | 10 | 6 | 0 | Send the event to the circular area on port 2002 |
| [DenmEventSourceCoordinates.test](protocol/itsg5/DenmEventSourceCoordinates.test) | Baseline | Regression | 0 | 1 | 0 | Reject a configured longitude that wraps to valid wire coordinates |
| [GeoNetworkingDccNet.test](protocol/itsg5/GeoNetworkingDccNet.test) | Baseline | Mixed | 5 | 2 | 0 | Install the remote SHB congestion metadata |
| [GeoNetworkingExpiry.test](protocol/itsg5/GeoNetworkingExpiry.test) | gpt-6.2-sol | Regression | 0 | 1 | 0 | Observe a 10 ms location lifetime at the middle station across two announcements by the first peer and intervening traffic from another peer |
| [GeoNetworkingGbc.test](protocol/itsg5/GeoNetworkingGbc.test) | Baseline | Mixed | 9 | 3 | 0 | Prevent propagation back out of the area from a known inside sender |
| [GeoNetworkingOrientedGbc.test](protocol/itsg5/GeoNetworkingOrientedGbc.test) | Baseline | Unresolved | 2 | 1 | 1 | Must a GeoBroadcast preserve the two distinct requested dimensions? |
| [GeoNetworkingShb.test](protocol/itsg5/GeoNetworkingShb.test) | Baseline | Mixed | 5 | 4 | 0 | SHB encapsulation, lifetime, position and priority |
| [ItsG5EndToEnd.test](protocol/itsg5/ItsG5EndToEnd.test) | Baseline | Mixed | 2 | 1 | 0 | Use format-appropriate GeoNetworking encapsulation at every observed hop |
| [ItsPosition.test](protocol/itsg5/ItsPosition.test) | Baseline | Regression | 0 | 2 | 0 | Sample at a nonzero geographic origin and epoch |
| [MapemDissemination.test](protocol/itsg5/MapemDissemination.test) | Baseline | Mixed | 2 | 4 | 0 | Use MAPEM port 2003 in the selected SHB stack |
| [SpatemDissemination.test](protocol/itsg5/SpatemDissemination.test) | gpt-6.2-sol | Unresolved | 3 | 3 | 1 | Does TimeMark require the indefinite value at exactly one hour? |
| [VanetzaInteroperability.test](protocol/itsg5/VanetzaInteroperability.test) | Baseline | Unresolved | 1 | 5 | 1 | Which single-hop broadcast octets carry DCC-MCO? |

### `tests/protocol/itsg5/vanetza`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [run_interop.py](protocol/itsg5/vanetza/run_interop.py) | gpt-6.2-sol | Regression | 0 | 1 | 0 | The driver compares peer inputs and requires the peer receiver to succeed |

### `tests/protocol/lin`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [LinMasterPolling.test](protocol/lin/LinMasterPolling.test) | Baseline | Mixed | 2 | 1 | 0 | Direct polling repeats the previous master sample and picks up the updated one |
| [LinSchedules.test](protocol/lin/LinSchedules.test) | gpt-6.2-sol | Mixed | 5 | 2 | 0 | Collision resolution starts at the next slot and resumes at the following normal entry |
| [LinUnconditional.test](protocol/lin/LinUnconditional.test) | Baseline | Mixed | 3 | 1 | 0 | Nominal unconditional transfers carry independently specified sync, parity, data and enhanced checksums |

### `tests/protocol/someip`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [SomeIpDiscovery.test](protocol/someip/SomeIpDiscovery.test) | Baseline | Mixed | 7 | 10 | 0 | One Find encodes service 0x1234, instance 1 and version 1.0 |
| [SomeIpProvider.test](protocol/someip/SomeIpProvider.test) | gpt-6.2-sol | Mixed | 2 | 1 | 0 | The multicast provider matches any instance and its own instance but ignores a different concrete instance |

### `tests/protocol/wifi/itsg5`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [HcfDataAdmission.test](protocol/wifi/itsg5/HcfDataAdmission.test) | Baseline | Regression | 0 | 2 | 0 | Defer pending data, release the grant and resume on revised eligibility |
| [ItsG5DccAirtime.test](protocol/wifi/itsg5/ItsG5DccAirtime.test) | Baseline | Mixed | 5 | 3 | 0 | Respect minimum off-time before the second protected attempt |
| [ItsG5LocalBusyRatio.test](protocol/wifi/itsg5/ItsG5LocalBusyRatio.test) | Baseline | Mixed | 1 | 1 | 0 | Profile 1 busy time for overlapping and threshold-bracketing signals |
| [ItsG5Profile1.test](protocol/wifi/itsg5/ItsG5Profile1.test) | Baseline | Mixed | 2 | 2 | 0 | Transmit a single 10 MHz PPDU at each mandatory profile 1 rate |
| [ItsG5Profile2Congestion.test](protocol/wifi/itsg5/ItsG5Profile2Congestion.test) | Baseline | Mixed | 2 | 2 | 0 | Report profile 2 busy percentage and convert to ratio each 100 ms |
| [ItsG5Profile2Formats.test](protocol/wifi/itsg5/ItsG5Profile2Formats.test) | Baseline | Unresolved | 4 | 4 | 1 | Must the NGV responder set ACK Duration/ID to 2 µs in run 10? |
| [NgvPpdu.test](protocol/wifi/itsg5/NgvPpdu.test) | gpt-6.2-sol | Unresolved | 4 | 2 | 1 | Which coefficient order determines the four transmitted NGV-SIG CRC bits? |
| [OcbDataExchange.test](protocol/wifi/itsg5/OcbDataExchange.test) | Baseline | Mixed | 2 | 2 | 0 | OCB group and individual direct addressing in runs 0 and 1 |
| [OcbEdca.test](protocol/wifi/itsg5/OcbEdca.test) | Baseline | Mixed | 5 | 1 | 0 | Initial OCB contention window and access delay for one priority per category |
| [OcbReceiveFiltering.test](protocol/wifi/itsg5/OcbReceiveFiltering.test) | Baseline | Mixed | 2 | 2 | 0 | Runs 0 and 1 reject foreign RA and non-wildcard broadcast BSSID |

### `tests/runner`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [test_changed.py](runner/test_changed.py) | gpt-6.1-terra | Regression | 0 | 3 | 0 | Select local fixture edits relative to a Git revision |
| [test_fleet_changed.py](runner/test_fleet_changed.py) | gpt-6.1-terra | Regression | 0 | 4 | 0 | Select fleet paths for local edits and a scoped Git base |
| [test_native_runner.py](runner/test_native_runner.py) | gpt-6.2-sol | Regression | 0 | 5 | 0 | Native dispatch, selection, isolation, failure and profiling |
| [test_performance.py](runner/test_performance.py) | gpt-6.1-terra | Regression | 0 | 6 | 0 | Gate replay and per-mode timing comparisons and suppress new timing files on failure |
| [test_quality.py](runner/test_quality.py) | gpt-6.2-sol | Regression | 0 | 3 | 0 | Test classification catches missing files, incomplete records and stale reports |
| [test_setenv.py](runner/test_setenv.py) | Baseline | Regression | 0 | 1 | 0 | Build environment selection and validation |
| [test_smoke.py](runner/test_smoke.py) | gpt-6.2-sol | Regression | 0 | 1 | 0 | Parallel smoke preserves stdout while two scenarios overlap and signals sampled failures |

### `tests/unit`

| Test | Review | Classification | Supported | Regression | Open | Example claim |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [AcfCan_1.test](unit/AcfCan_1.test) | gpt-6.2-sol | Mixed | 1 | 3 | 0 | Ignore reserved fields on receipt of a TSCF version 0 batch with Classical CAN and CAN FD ACF_CAN records |
| [BrakeCommand_1.test](unit/BrakeCommand_1.test) | Baseline | Regression | 0 | 4 | 0 | The enable snapshot has the fixed eight-byte encoding and survives zero padding |
| [CanBitTiming_1.test](unit/CanBitTiming_1.test) | gpt-6.2-sol | Mixed | 8 | 13 | 0 | DLC and payload length conversion |
| [CanFrameVectors_1.test](unit/CanFrameVectors_1.test) | Baseline | Mixed | 7 | 1 | 0 | Classical data and extended remote encoding and acceptance |
| [CanProtocolPrinter_1.test](unit/CanProtocolPrinter_1.test) | Baseline | Regression | 0 | 2 | 0 | CAN and ISO-TP packet summaries |
| [CpmCodec_1.test](unit/CpmCodec_1.test) | gpt-6.2-sol | Mixed | 2 | 2 | 0 | Encode a cyclist and a car and decode selected fields of the cyclist |
| [CrossingTracks_1.test](unit/CrossingTracks_1.test) | gpt-6.2-sol | Regression | 0 | 3 | 0 | Select a staggered pair of Type-A tracks together |
| [DiagnosticWire_1.test](unit/DiagnosticWire_1.test) | gpt-6.2-sol | Regression | 0 | 4 | 0 | Read, extended session refresh and expiry |
| [E2eProtection_1.test](unit/E2eProtection_1.test) | gpt-6.2-sol | Mixed | 1 | 4 | 0 | Three first-counter CRC vectors |
| [FacilitiesPeer28.test](unit/FacilitiesPeer28.test) | gpt-6.2-sol | Regression | 0 | 4 | 0 | CAM generation delta 65535 |
| [FlexRayApplicationMessageCodec_1.test](unit/FlexRayApplicationMessageCodec_1.test) | Baseline | Regression | 0 | 2 | 0 | Big-endian minimum and invalid lengths |
| [FlexRayClockCorrection_1.test](unit/FlexRayClockCorrection_1.test) | Baseline | Mixed | 5 | 2 | 0 | Trimming and signed truncation |
| [FlexRayFrameCodec_1.test](unit/FlexRayFrameCodec_1.test) | Baseline | Mixed | 2 | 1 | 0 | Serialize five headers and calculate startup header CRC |
| [GeoNetworkingArea_1.test](unit/GeoNetworkingArea_1.test) | Baseline | Mixed | 3 | 1 | 0 | Include the rectangular corner and exclude its outer neighbor |
| [GeoNetworkingIntrospection_1.test](unit/GeoNetworkingIntrospection_1.test) | Baseline | Mixed | 1 | 4 | 0 | Decode GBC subtypes, sequence and oriented area fields |
| [Ieee80211Ofdm10MHzBandwidth_1.test](unit/Ieee80211Ofdm10MHzBandwidth_1.test) | Baseline | Regression | 0 | 2 | 0 | Expose eight OFDM mode objects |
| [ItsGroupC_1.test](unit/ItsGroupC_1.test) | gpt-6.1-terra | Regression | 0 | 4 | 0 | Accept the MAPEM control and reject the sampled Group C MapData and LaneAttributes variants |
| [IvimRoadworkNext_1.test](unit/IvimRoadworkNext_1.test) | gpt-6.2-sol | Regression | 0 | 2 | 0 | Extended IVIM vector |
| [IvimRoadwork_1.test](unit/IvimRoadwork_1.test) | gpt-6.2-sol | Regression | 0 | 2 | 0 | IVIM update and cancellation UPER vectors |
| [SignalPriority_1.test](unit/SignalPriority_1.test) | gpt-6.2-sol | Mixed | 1 | 2 | 0 | Encode one request and one grant with selected field decoding |
| [SomeIpMessageTypes_1.test](unit/SomeIpMessageTypes_1.test) | gpt-6.2-sol | Mixed | 3 | 1 | 0 | Plain and segmented message type octets |
| [SomeIpReassembly_1.test](unit/SomeIpReassembly_1.test) | gpt-6.2-sol | Mixed | 4 | 1 | 0 | Active session boundaries and rejection of zero |
| [SomeIpTpBitFields_1.test](unit/SomeIpTpBitFields_1.test) | gpt-6.2-sol | Mixed | 2 | 2 | 0 | Serialize exact TP error pieces with aligned continuing data and clear reserved flags |
| [SomeIpTpBoundary_1.test](unit/SomeIpTpBoundary_1.test) | gpt-6.1-terra | Supported | 1 | 0 | 0 | Serialized TP response bytes across two full payload segments |
| [SomeIpTpFaults_1.test](unit/SomeIpTpFaults_1.test) | gpt-6.2-sol | Mixed | 2 | 1 | 0 | Withhold spurious responses on short TP words and high offsets while other and fresh transfers complete |
| [SomeIpTpIdentity_1.test](unit/SomeIpTpIdentity_1.test) | gpt-6.2-sol | Supported | 2 | 0 | 0 | Preserve supplied message and request identifiers and code across all three pieces for the five TP type pairs |
| [SomeIpTpIsolation_1.test](unit/SomeIpTpIsolation_1.test) | gpt-6.2-sol | Mixed | 3 | 1 | 0 | Reassemble four concurrent requests distinguished by IP address or port or client ID while ignoring the reserved bits |
| [SomeIpTpPartition_1.test](unit/SomeIpTpPartition_1.test) | gpt-6.1-terra | Mixed | 1 | 1 | 0 | Fill continuing response pieces to the default 1392-byte data limit |
| [SomeIpTpReceiveLimits_1.test](unit/SomeIpTpReceiveLimits_1.test) | gpt-6.2-sol | Mixed | 3 | 1 | 0 | Reassemble response tails of 1391 through 1396 bytes after 1392 continuing bytes in either order |
| [SomeIpTpReturnCode_1.test](unit/SomeIpTpReturnCode_1.test) | gpt-6.2-sol | Mixed | 1 | 1 | 0 | Deliver the return code of complete three-piece error messages in both segment orders |
| [SomeIpTpReverse_1.test](unit/SomeIpTpReverse_1.test) | gpt-6.2-sol | Supported | 2 | 0 | 0 | Prevent completion using an old suffix after a descending gap and accept a new three-piece response |
| [SomeIpTpSession_1.test](unit/SomeIpTpSession_1.test) | gpt-6.2-sol | Supported | 2 | 0 | 0 | Start the next response across a session rollover on one peer tuple |
| [SomeIpTransport_1.test](unit/SomeIpTransport_1.test) | gpt-6.2-sol | Regression | 0 | 6 | 0 | Subscription option index and selected fields |
| [SomeIpTypeDomain_1.test](unit/SomeIpTypeDomain_1.test) | gpt-6.1-terra | Supported | 1 | 0 | 0 | Encode only the ten assigned message type octets and map each base type to its TP counterpart |
| [SumoRoadGeometry.test](unit/SumoRoadGeometry.test) | Baseline | Regression | 0 | 4 | 0 | Normal lane and junction geometry retains signed XY and drops elevation without reapplying offset |
| [VamCodec_1.test](unit/VamCodec_1.test) | gpt-6.1-terra | Mixed | 1 | 3 | 0 | Encode one cyclist VAM and read its principal fields |
