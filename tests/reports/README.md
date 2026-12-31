# Independent test reviews

[CAN](black-box/99/README.md) checks extended identifiers, mixed formats and delayed arbitration samples. [FlexRay](black-box/100/README.md) accepts both signed startup limits and rejects a deviation one tick beyond either limit. [TSN](black-box/101/README.md) tracks two streams with overlapping sequence numbers through an Ethernet MAC. [PC5](black-box/102/README.md) changes the receive map independently of transmit selection and exercises exceptional resources when sensing is unavailable.

[Local CAN arbitration](black-box/94/README.md) now samples propagated bids and handles [ties and shutdown](black-box/98/README.md). [FlexRay](black-box/95/README.md) distinguishes one startup identity from two during passive recovery. [TSN](black-box/96/README.md) checks R-tag decoding across sequence wrap and at timer expiry. [PC5](black-box/97/README.md) applies encoded common and dedicated time maps and reuses a stored map across cells.

[CAN arbitration](black-box/90/README.md) reverses receiver delivery order when distances swap, while the central decision stays fixed. [FlexRay](black-box/91/README.md) combines oscillator changes with six cycles of complete channel loss. [TSN recovery](black-box/92/README.md) checks sequence wrap and timer reloads after discards. [PC5](black-box/93/README.md) now distinguishes target-carrier coverage from configuration supplied on another carrier.

[CAN FD feedback](black-box/89/README.md) now reports the final CRC comparison and its reaction across the delimiter. [Passive-state tests](black-box/84/README.md) check both error counters and the transmitted error state indicator. [FlexRay](black-box/85/README.md) checks macrotick placement through channel loss. Ethernet checks cover [short PLCA opportunities](black-box/86/README.md) and [late redundant frames](black-box/87/README.md). [PC5](black-box/88/README.md) retains the prior time pool during scripted acquisition.

[Review 83](black-box/83/README.md) checks vector recovery at the forward window boundary and after a timeout. [Review 77](black-box/77/README.md) identifies six unsupported Group C payloads across four ETSI message types.

[CAN FD frame validity](black-box/82/README.md) now covers all 16 data length codes in both FD formats with BRS set. A dominant final EOF bit permits reception while preventing sender confirmation. Separate reviews cover [five arbitration boundaries](black-box/78/README.md) and [secondary sample timing](black-box/79/README.md). FlexRay checks cover [changing oscillator drift](black-box/80/README.md) and [both rate limits](black-box/81/README.md).

**[RODAS PLCA participants recover after invalid carrier and stop at opportunity 255](black-box/76/README.md).** The edge example selects the new participant. The [CAN review](black-box/74/README.md) checks extended-format arbitration and retry, and the [FlexRay review](black-box/75/README.md) checks the positive rate limit under drift.

[Review 73](black-box/73/README.md) verifies that the ACF decoder ignores 69 reserved bits in a mixed Classical CAN and CAN FD batch. The fixture passed in release and debug.

**[SOME/IP-TP reached Edge](black-box/69/README.md) and [Classical CAN and CAN FD reached Survey](black-box/70/README.md).** Thirteen more SOME/IP-TP assessments have bounded verification.
[FlexRay clock checks](black-box/71/README.md) distinguish the order of rate calculations and follow recovery. [PLCA diagnostics](black-box/72/README.md) reproduced transmission after unvalidated carrier and counting beyond opportunity ID 255 in extended INET.

**[SOME/IP-TP reached Core](black-box/64/README.md) and [FlexRay TT-D reached Survey](black-box/68/README.md).** That snapshot had 29 verified and 160 partial assessments across 228 rows.
[CAN arbitration](black-box/65/README.md) and [PLCA recovery](black-box/66/README.md) have new fixtures. The [ISO-TP replay](black-box/67/README.md) leaves the source-dependent verdicts open.

[Review 63](black-box/63/README.md) checks SOME/IP-TP final segments, UDP matching and complete wheel notifications at two clients.

[Review 62](black-box/62/README.md) checks PLCA coordinator activation and refreshes the CAN and ISO-TP debug evidence.

[Review 61](black-box/61/README.md) covers six new regression files for
PC5 and emergency replay, braking analysis, CAN and the SUMO backends.

[Review 60](black-box/60/README.md) verifies five more assessments and
adds bounded evidence to four others. Use the [priorities](black-box/60/priorities.csv)
to select the next condition and the [citation review](black-box/60/citations.csv)
to distinguish role matches from separate observations.

The [Review 45 follow-up](black-box/45/6d6ffe09/README.md) refreshes
292 executions after the CAN and CPM changes in `6d6ffe09`.

[Reviews 45–59](black-box/59/README.md) link current executions to 219 of
228 assessments. Start with the [run ledger](black-box/45/README.md),
[feature inventory](black-box/46/README.md), [source decisions](black-box/47/README.md)
and [standard-derived checks](black-box/48/README.md). The protocol reports cover
[SOME/IP-TP](black-box/49/README.md), [CAN](black-box/50/README.md),
[ISO-TP](black-box/51/README.md), [FlexRay](black-box/52/README.md),
[TSN](black-box/53/README.md), [PC5](black-box/54/README.md),
[AUTOSAR](black-box/55/README.md), [ITS-G5](black-box/56/README.md),
[J1939](black-box/57/README.md) and [sampling phase](black-box/58/README.md).

[Reviews 32–44](black-box/34/README.md) link executions to 217 of 227 assessments.
The series covers [SOME/IP-TP sender policy](black-box/32/README.md),
[receiver isolation](black-box/33/README.md), [CAN errors](black-box/35/README.md),
[redundancy and rollover](black-box/36/README.md), [duplex links and clocks](black-box/37/README.md),
[ISO-TP WAIT budgets](black-box/38/README.md), [FlexRay timing](black-box/39/README.md),
[PC5 selection](black-box/40/README.md), [AUTOSAR](black-box/41/README.md),
[ITS-G5](black-box/42/README.md), [J1939](black-box/43/README.md) and
[electrical model sensitivity](black-box/44/README.md).

[Review 31](black-box/31/README.md) checks serialized SOME/IP-TP responses around the two-segment boundary. Four unit fixtures and the wheel-event capture checker passed in both extended builds.

[Review 30](black-box/30/README.md) verifies the extended Flow Control target and two bounded PC5 encodings. It also examines bridge scale, clock handover, diagnostic broadcasts, distributed shutdown, trust updates and an offline waveform replay.

Use [test status and quality](../STATUS.md) to see what the current suite checks. Use these reports to find the test inputs, observations and limits behind an earlier result.

[Review 29](black-box/29/README.md) compares directed transport with Linux, checks multicast lookups and two-way TSN traffic, and follows clock selection, cellular admission, shutdown and key changes through to the receiver.

The [end-station and receiver review](black-box/28/README.md) assesses each TSN endpoint separately and follows three competing queues, beacon loss, clock failover, CAN aborts, PC5 admission, network shutdown and station credentials through to observable results.

The [vehicle network and facilities review](black-box/27/README.md) traces 64 stream paths, clock selection, CAN service metadata, ISO-TP deadlines, PC5 capacity, AUTOSAR restart and independently generated messages to recorded inputs and results.

The [receiver and timing review](black-box/26/README.md) explains where Linux ISO-TP and 5G-LENA differ from RODAS, then traces station authorization, network management and wired timing to focused execution records.

The [signal and vehicle profile review](black-box/25/README.md) connects NGV bit order, PC5 selection and feedback, two IVIM vectors and AUTOSAR receiver behavior to the [standards assessment](conformance/README.md).

The [SOME/IP-TP review](black-box/24/README.md) follows 65,538 wheel events through Session ID rollover and explains why reducing receiver capacity by one byte prevents delivery. The [standards follow-up](conformance/clarifications.md) compares competing interpretations of the NGV checksum.

The [standards assessment](conformance/README.md) connects the protocol matrix to independent peer comparisons and the seven open standards questions. The [transport and PC5 review](black-box/23/README.md) records 213 native release results and the new ISO-TP, SOME/IP and PC5 checks.

The [recovery review](black-box/22/README.md) distinguishes a missing receipt, a relay interruption and a radio coverage gap.

The [hybrid and direct radio review](black-box/21/README.md) examines a one-way failure, PC5 overlap and feedback, and cooperative speed requests.

The [cellular warning review](black-box/20/README.md) follows the same DENM through a nearby server, a MEC host and a hybrid receiver.

The [crossing prediction review](black-box/19/README.md) follows the second pedestrian, late interventions, radio scheduling and gateway failures.

The [degraded perception review](black-box/18/README.md) compares bounded braking policies and explains why delaying release can create a second conflict.

The [signalized junction review](black-box/17/README.md) follows two separate braking interventions and compares signed observations, interrupted commands and competing traffic.

The [emergency braking review](black-box/16/README.md) follows the first crossing warning through the vehicle network to the measured stopping position.

The [multi-object perception review](black-box/15/README.md) covers track selection, measurement age, segmentation, sensor controls and the observed speed response.

The [clock recovery and transport review](black-box/14/README.md) compares three synchronized Ethernet runs and eight J1939 and brake traffic runs on both INET builds.

The [automotive communications review](black-box/13/README.md) covers six files. It traces five protocol changes to their source material and separates the black-box verdicts from the execution and packet evidence.

The [twelfth review](black-box/12/README.md) showed that a file could pass after just one of 14 requested runs. The [follow-up](black-box/12/followup/README.md) explains how the runner now checks each run and how the reviewers verified the correction. Its [native results](black-box/12/followup/native.csv) list the checks applied to each fixture in debug and release.

The [coverage follow-up](black-box/12/coverage-followup/README.md) records six independent fixture reviews and seven negative controls. It explains how a wildcard Find exposed a SOME/IP provider defect and which checks distinguish the corrected behavior.

## Black-box review history

Reviewers first read each test, its inputs and its helpers to determine what would make it fail. They then compared those observations with the stated claims. Each row describes the suite at the time of that review. The early reviews grouped assertions differently, so the counts alone cannot measure progress.

| Review | Files | Groups or claims | Findings and subsequent work |
| --- | ---: | ---: | --- |
| [05](black-box/05/README.md) | 222 | 647 | [69 open groups](black-box/05/assessments.csv) included duplicate FlexRay notifications that could pass unnoticed. [Review 06 tracked each correction](black-box/06/dispositions.csv). |
| [06](black-box/06/README.md) | 222 | 900 | Stronger tests exposed early GeoBroadcast expiry and duplicate ISO-TP reception. The [assessment](black-box/06/assessments.csv) recorded 94 open claims. |
| [07](black-box/07/README.md) | 222 | 908 | The [finding register](black-box/07/findings.csv) traced 76 resolved items and 48 open claims, including new findings. |
| [08](black-box/08/README.md) | 222 | 913 | [47 claims remained open](black-box/08/findings.csv). The [timing and padding comparisons](black-box/08/standards.md) identified two framework issues. |
| [09](black-box/09/README.md) | 222 | 915 | The extended framework adopted the timing and padding corrections. [16 claims remained open](black-box/09/findings.csv). |
| [10](black-box/10/README.md) | 224 | 927 | [24 findings](black-box/10/findings.csv) included remaining CAN evidence gaps and seven standards questions. |
| [11](black-box/11/README.md) | 229 | 943 | The [five CAN findings](black-box/11/findings.csv) prompted a [CAN follow-up](black-box/11/can-followup/README.md). Separate reports cover [standards evidence](black-box/11/standards-followup/README.md) and [unfinished observation windows](black-box/11/guard-followup/README.md). |
| [12](black-box/12/README.md) | 237 | 976 | [Controlled changes](black-box/12/controls.md) exposed missing run and sample checks. The [follow-up](black-box/12/followup/README.md) records 389 individually verified runs per build and a new runner claim. |
| [13](black-box/13/README.md) | 6 | 37 | Five targeted native fixtures and the release comparison script. The [input hashes](black-box/13/inputs.sha256) identify the reviewed snapshot. |
| [14](black-box/14/README.md) | 1 | 7 | Clock loss and recovery, J1939 frame comparisons and brake delays. The [input hashes](black-box/14/inputs.sha256) cover the checker and experiment inputs. |
| [15](black-box/15/README.md) | 2 | 7 | Multi-object crossing and track lifetime. The [paired summaries](black-box/15/comparison.csv) cover 46 configurations and repetitions per mode. |
| [16](black-box/16/README.md) | 1 | 3 | Cooperative emergency braking. The [comparison](black-box/16/comparison.csv) records sampled clearance, command latency and the paired sensor controls. |
| [17](black-box/17/README.md) | 1 | 4 | Repeated braking and verification overload. The [comparison](black-box/17/comparison.csv) includes six paired seeds on each of two routes. |
| [18](black-box/18/README.md) | 1 | 4 | Retention and filtered clearance over [148 recorded runs](black-box/18/comparison.csv). |
| [19](black-box/19/README.md) | 1 | 5 | Footprint prediction, report scheduling, urban observers and protected brake commands in [62 release runs](black-box/19/comparison.csv). |
| [21](black-box/21/README.md) | 1 | 10 | Handover gaps, adaptive and redundant paths, PC5 feedback and MEC cooperation. |
| [20](black-box/20/README.md) | 1 | 4 | Bidirectional 5G traffic, serving-cell changes and [braking times](black-box/20/comparison.csv) over ITS-G5, NR and hybrid delivery. |

The [corrections plan](../../plan/pending/automotive-test-corrections.md#first-review-decisions-and-evidence-limits) preserves the first four reviews. The [open questions](../STATUS.md#open-claims) track the current status of disputed or unavailable requirements.

## Reproducing a result

Start with the revision and environment in the report. Source line numbers and input hashes refer to that snapshot. Run commands from the repository root unless the report specifies another directory. Some controls require a particular INET checkout, standards files or saved simulation recordings. A control that changes a specific source line can stop applying after a fixture changes.

For an exact historical replay, use the commands and control scripts from the same revision as the report. Older revisions stored the reports under `audit/`. The copies here use the current directory layout.

## Adding a report

1. Create `black-box/NN/README.md` for the next review. Record the reviewed revision, selected files, build modes, reference editions and limits. Separate source review from executed checks.
2. Keep the assessment tables, input hashes and small reproduction scripts with the report. Use names such as `controls.py` for historical experiments. The [test inventory](../quality/README.md#what-the-check-covers) reserves names such as `check_*.py` for active tests.
3. Put later corrections in a `followup/` subdirectory or a named follow-up directory when several investigations share a review. Link the original finding to the new evidence.
4. Update this index and the execution evidence in [STATUS.md](../STATUS.md). Keep the current verdicts in the [claim register](../quality/claims.csv). Check links from a clean checkout and run `make check-python`.

Keep working notes in the repository's ignored `audit/` directory and generated runs in `out/`. Store lasting explanations of protocol behavior in [project evidence](../../doc/project/evidence/).
