# RODAS standards assessment

[CAN](../black-box/99/README.md) checks extended identifiers, mixed formats and delayed arbitration samples. [FlexRay](../black-box/100/README.md) accepts both signed startup limits and rejects a deviation one tick beyond either limit. [TSN](../black-box/101/README.md) tracks two streams with overlapping sequence numbers through an Ethernet MAC. [PC5](../black-box/102/README.md) changes the receive map independently of transmit selection and exercises exceptional resources when sensing is unavailable.

[Local CAN arbitration](../black-box/94/README.md) now samples propagated bids and handles [ties and shutdown](../black-box/98/README.md). [FlexRay](../black-box/95/README.md) distinguishes one startup identity from two during passive recovery. [TSN](../black-box/96/README.md) checks R-tag decoding across sequence wrap and at timer expiry. [PC5](../black-box/97/README.md) applies encoded common and dedicated time maps and reuses a stored map across cells.

[CAN arbitration](../black-box/90/README.md) reverses receiver delivery order when distances swap, while the central decision stays fixed. [FlexRay](../black-box/91/README.md) combines oscillator changes with six cycles of complete channel loss. [TSN recovery](../black-box/92/README.md) checks sequence wrap and timer reloads after discards. [PC5](../black-box/93/README.md) now distinguishes target-carrier coverage from configuration supplied on another carrier.

[CAN FD feedback](../black-box/89/README.md) now reports the final CRC comparison and its reaction across the delimiter. [Passive-state tests](../black-box/84/README.md) check both error counters and the transmitted error state indicator. [FlexRay](../black-box/85/README.md) checks macrotick placement through channel loss. Ethernet checks cover [short PLCA opportunities](../black-box/86/README.md) and [late redundant frames](../black-box/87/README.md). [PC5](../black-box/88/README.md) retains the prior time pool during scripted acquisition.

[Review 83](../black-box/83/README.md) checks vector recovery at the forward window boundary and after a timeout. [Review 77](../black-box/77/README.md) identifies six unsupported Group C payloads across four ETSI message types. See the [TSN amendments](tsn-amendments.md) and [PC5 provisioning and coverage transitions](pc5-provisioning.md) for the limits of these profiles.

[CAN FD frame validity](../black-box/82/README.md) now covers all 16 data length codes in both FD formats with BRS set. A dominant final EOF bit permits reception while preventing sender confirmation. Separate reviews cover [five arbitration boundaries](../black-box/78/README.md) and [secondary sample timing](../black-box/79/README.md). FlexRay checks cover [changing oscillator drift](../black-box/80/README.md) and [both rate limits](../black-box/81/README.md).

**[RODAS PLCA participants recover after invalid carrier and stop at opportunity 255](../black-box/76/README.md).** The edge example selects the new participant. The [CAN review](../black-box/74/README.md) checks extended-format arbitration and retry, and the [FlexRay review](../black-box/75/README.md) checks the positive rate limit under drift.

[Review 73](../black-box/73/README.md) verifies the IEEE 1722-2025 reserved-field rule for one mixed ACF batch. The [edition review](../../../doc/project/evidence/standard/selection.md#acf-gateway) records the remaining limits on ACF framing and autonomous PC5 resource selection. See the [assessment counts](../../../doc/project/evidence/conformance/status.md).

**[SOME/IP-TP reached Edge](../black-box/69/README.md) and [Classical CAN and CAN FD reached Survey](../black-box/70/README.md).** Thirteen more SOME/IP-TP assessments have bounded verification.
[FlexRay clock checks](../black-box/71/README.md) distinguish the order of rate calculations and follow recovery. [PLCA diagnostics](../black-box/72/README.md) reproduced transmission after unvalidated carrier and counting beyond opportunity ID 255 in extended INET.

**[SOME/IP-TP reached Core](../black-box/64/README.md) and [FlexRay TT-D reached Survey](../black-box/68/README.md).** That snapshot had 29 verified and 160 partial assessments across 228 rows.
[CAN arbitration](../black-box/65/README.md) and [PLCA recovery](../black-box/66/README.md) have new fixtures. The [ISO-TP replay](../black-box/67/README.md) leaves the source-dependent verdicts open.

**[Review 63](../black-box/63/README.md) verifies six more SOME/IP-TP conditions.** That snapshot had 26 verified and 163 partial assessments.

The [SOME/IP-TP Core audit](someip-core.md) records the gaps that led to Reviews 63 and 64.

[Review 62](../black-box/62/README.md) adds direct evidence for PLCA coordinator status. The assessment remains partial because live PHY control and management access are still open.

**[Review 60](../black-box/60/README.md) brings the total to 20 verified
and 169 partial assessments.** Nine of the 46 partial assessments with
pinned sources and only regression evidence gained direct support.
The [citation review](../black-box/60/citations.csv) links 27 existing
claims to CAN, FlexRay, CAM and BTP roles. The other 95 require separate
scope decisions.

The [Review 45 follow-up](../black-box/45/6d6ffe09/README.md) refreshes
292 executions after the CAN and CPM changes in `6d6ffe09`.

**[Reviews 45–59](../black-box/59/README.md) link 219 of 228 assessments to fresh executions.**
[Descending gap controls](../black-box/49/README.md) bring the number of verified conditions to 15.
The [profile summary](../../../doc/project/evidence/conformance/status.md) recorded Survey for
SOME/IP-TP and leaves five achieved levels undeclared. Use the
[feature inventory](../black-box/46/README.md) to trace a claim to its role,
then consult the [source decisions](../black-box/47/README.md) before interpreting a passing run.

**[Reviews 32–44](../black-box/34/README.md) link 217 of 227 assessments to executions.**
The [sender](../black-box/32/README.md) and [receiver](../black-box/33/README.md)
checks verify two bounded SOME/IP-TP conditions. The [profile summary](../../../doc/project/evidence/conformance/status.md)
records 14 verified, 174 partial, nine optional, four missing and 26 unresolved
assessments. The [execution audit](../black-box/34/README.md#execution-audit)
identifies the three selected roles that still lack linked runs.

**[Review 31](../black-box/31/README.md) links all 36 SOME/IP-TP assessments to executions.** Exact response bytes across a segmentation boundary extend 12 rows. Fresh captures supply the first matrix runs for 00732 and 00736. The [profile summary](../../../doc/project/evidence/conformance/status.md) now records execution evidence for 207 of 227 assessments. The verdicts remain unchanged.

**[Review 30](../black-box/30/README.md) assesses 227 conditions.** Twelve are verified, 176 partial, four missing, nine optional and 26 unresolved. [Extended Flow Control](wired-30.md) moved from partial to verified for the first target byte. Two new verified rows cover [PC5 control fields and message bytes](pc5-30.md), while service establishment moved from missing to partial. The [bridge](tsn-30.md), [clock](clock-30.md), [shutdown and freshness](autosar-30.md) and [revocation](facilities-30.md) experiments extend existing rows. The [first waveform comparison](physical-30.md) leaves electrical qualification open.

**[Review 29](../black-box/29/README.md) assesses 225 conditions.** Nine are verified, 176 partial, five missing, nine optional and 26 unresolved. [PC5 SCI](pc5-29.md) moved from missing to partial because the receiver now uses decoded information bits for a restricted profile. The [TSN bridge and endpoints](tsn-29.md), [clock selection](clock-29.md), [Linux transport comparison](wired-29.md), [paired channels and freshness](autosar-29.md) and [key revocation](facilities-29.md) extend the observations behind existing assessments. The [physical-layer roadmap](physical-roadmap.md) separates three electrical validation projects from packet-level tests.

**[Review 28](../black-box/28/README.md) assesses 225 conditions.** Nine are verified, 175 partial, six missing, nine optional and 26 unresolved. The [end-station declaration](pcs-28.md) records 58 answers for each endpoint. The [competing streams and CAN exchanges](wired-28.md), [gPTP failover](clock-28.md), [PC5 headers](pc5-28.md), [AUTOSAR restart](autosar-28.md) and [facilities receivers](facilities-28.md) explain what changed and where the evidence stops.

**[Review 27](../black-box/27/README.md) adds evidence for all four previously untested assessments.** Its 220 assessments included nine verified conditions, 168 partial, nine missing, nine optional and 25 unresolved. The [Classical CAN check](wired-27.md) verifies retention of DLC 8–15 for eight bytes in both frame formats. The [stream and shaping](tsn-27.md) and [clock selection](clock-27.md) experiments leave profile requirements open. The [PC5](pc5-27.md), [AUTOSAR](autosar-27.md) and [facilities](facilities-27.md) comparisons explain the limits of their reference models.

**[Review 26](../black-box/26/README.md) records 55 focused fixture executions.** The [vehicle assessment](vehicle.md) now contains 98 rows, including separate AUTOSAR CanTp observations. The [interrupted transfer comparison](isotp-next.md) shows where RODAS and Linux differ. New [CAN XL](can-next.md), [FlexRay](flex-next.md) and [time-sensitive networking](tsn-next.md) checks locate the observed timing boundaries.

The [PC5 comparison](pc5-next.md) explains six feedback disagreements with 5G-LENA and identifies differences in capacity and decoding. The [IVIM experiments](ivim-next.md) combine independent payload decoding with simulated station authorization. The [AUTOSAR experiments](autosar-next.md) cover transmit confirmations, coordinator state, multicast and restart behavior.

All 36 SOME/IP-TP assessment rows now link to specific test observations. [Review 24](../black-box/24/README.md) covers the six previously unlinked rows. It includes a release capture spanning Session ID rollover, receiver limits and optional conflict cancellation. The [Scapy comparison](someip-peer.md) shows where independent packet construction agrees and automatic fragmentation differs.

[Seven standards questions](questions-28.md) remain open. RODAS now emits the four high NGV-SIG checksum bits first. The published HT and HE examples and the u-blox transmitter support this choice, while the polynomial labels still need clarification.

Review 30 began on `98b419fe`. Review 29 builds on `403b4d30`. Review 28 builds on `4e12817e`. Review 27 builds on `955f5232`. Review 26 builds on `184ab0bc`. [Review 25](../black-box/25/README.md) builds on `5ad1ce08`. Review 24 used `6a308f8d`. [Review 23](../black-box/23/README.md) records the earlier work based on `c0bca707`.

## What changed?

| Question | Finding and action |
| --- | --- |
| Can an ISO-TP receiver reply to a different address? | A destination byte identifies the receiver, so it cannot tell the receiver where to send a grant. A [configurable return address](isotp.md#changes-after-the-baseline) now handles asymmetric peers. |
| Can an invalid Single Frame interrupt a valid transfer? | RODAS now validates the length before resetting reassembly. The [boundary checks](../black-box/23/README.md) include all seven long CAN FD sizes. |
| Which SOME/IP messages can be segmented? | The [transport codec](../../../src/rodas/applications/someip/SomeIpTransport.cc) now handles requests, requests without replies, notifications, responses and errors. The receiver matches the configured base type and restores it on delivery. Existing two-argument assemblers still receive notifications. Application-specific RPC behavior remains unchanged. |
| Can the radio report a slot too late for an application? | Yes. A [3 ms budget](interop.md#when-the-two-pc5-selectors-disagree) exposed a difference from 5G-LENA despite equal candidate counts. An optional Release 16 minimum now allows the radio to report the slot before the sender checks the completion deadline. |

## How to read the matrix

Begin with [profiles.csv](profiles.csv). The rows identify an endpoint role, behavior, source, implementation or scenario, related claim IDs and a discriminating follow-up. Some rows identify an edition that still needs to be selected or a profile that has no direct test. A linked scenario may exercise a private message, a configured policy or a simplified physical model. Use the [claim register](../../quality/claims.csv) for the actual verdict and its scope.

The [clause inventory](clauses.csv) starts from documents independently of existing tests. It records 15,730 clause locations from [29 structured indexes](sources.csv) and 2,644 numbered PDF bookmarks from [15 additional documents](supplement.csv). PDF pages count from the cover. This is a navigation index. A heading can introduce multiple requirements, an optional feature or an informative example. An empty evidence cell means the mapping has not established a link. It says nothing about whether the implementation meets that clause. For example, IEEE 802.11-2024 §27.3.11.7.3 now resolves to PDF page 4217. The [wireless review](wireless.md#radio-121--ngv-sig-crc-order) explains why locating the CRC calculation still leaves the transmission order open.

The [SOME/IP transport assessment](someip.csv) goes one level deeper. It covers the 33 numbered specification items in AUTOSAR FO R22-11 §4.2.1.4 and two message-type definitions from the preceding text. Read `00726` as `PRS_SOMEIP_00726`. It has separate sender and receiver rows because the sender clears the reserved bits while the receiver ignores them. The 36 rows include optional behaviors, limits and uncovered cases. For instance, a single correct packet with session 7 cannot reveal whether an allocator reuses 7 for every subsequent message. Review 24 follows successive notifications on the wire, while the independent codec comparison checks their underlying format using a response.

Run the following from the repository root with Python 3 to generate the local report. No external documents are required for this step.

```bash
python3 _scripts/conformance-matrix.py
```

Open `out/conformance/matrix/index.html` in a browser to filter by protocol, status or claim. The verification workflow attaches the same report as `conformance-evidence` and adds the counts to the job summary. The standalone report job validates registered evidence. Extended native jobs also attach a dashboard using that job’s execution results.

* `assessments.csv` combines the vehicle, SOME/IP-TP and profile assessments. The [status definitions](vehicle.md) distinguish missing behavior, missing observations and unresolved applicability. The 25 unresolved assessments and the seven unresolved test claims count different things. Several roles can depend on one question, and some assessments have no test.
* `summary.md` counts the current assessments. The generator rejects duplicate assessments, unknown statuses and verified rows without supported claims or a passing latest release result for matching fixture bytes.
* `runs.csv` lists individual fixtures in [review 23](../black-box/23/native.csv), [review 26](../black-box/26/executions.csv), [review 27](../black-box/27/executions.csv), [review 28](../black-box/28/executions.csv), [review 29](../black-box/29/executions.csv), [review 30](../black-box/30/executions.csv), [review 31](../black-box/31/executions.csv), [reviews 32–44](../black-box/34/README.md), [reviews 45–59](../black-box/45/executions.csv), [reviews 60–71](../black-box/71/executions.csv), [reviews 73–102](../black-box/102/executions.csv) and any supplied native job. [Review 72](../black-box/72/README.md) records diagnostic traces separately. `history.csv` links those results to assessment rows through claim IDs. Repeated links do not count as additional executions. Python-only modules and the standalone 5G-LENA capacity comparison use the separate modes `python` and `reference`. Reviews 23 and 26 compare fixture bytes only. Reviews [27](../black-box/27/dependencies.csv), [28](../black-box/28/dependencies.csv), [29](../black-box/29/dependencies.csv), [30](../black-box/30/dependencies.csv), [31](../black-box/31/dependencies.csv), [32–44](../black-box/34/README.md#reproduce-the-series), [45–59](../black-box/45/README.md#reproduction), [60–71](../black-box/71/dependencies.csv) and [73–102](../black-box/102/dependencies.csv) also check selected input groups and report their comparisons separately in `dependencies.csv`. Supply `--inet-tree "$(git -C "$INET_ROOT" write-tree)"` to compare the staged INET tree. Omitting it leaves INET explicitly unchecked. A changed input flags the corresponding archived runs and prevents their use as the latest passing release evidence for verified rows. The groups cover selected sources, helpers and configurations. Unstaged INET edits, newly added files outside the manifest, toolchains and external builds require separate verification. Earlier reports without imported results remain available through the [report index](../README.md).
* To include a complete extended native job, append `--native-results PATH --mode release` or `--native-results PATH --mode debug` to the generator command, using the JSON Lines file from the same checkout’s `--durations` option. The importer rejects missing, duplicate or unregistered fixtures and flags failed runs even when a prior run passed. If a record includes a SHA-256 digest, the importer also requires it to match the fixture. The review 27–30 native records include these digests. Ordinary duration logs without them require the same checkout as the run.
* `out/conformance/matrix/clauses.csv` retains all 18,374 locations and adds profile names, literal claim references and source hashes. The literal matcher recognizes explicit dotted numbers under selected edition prefixes. It does not expand ranges or transfer a citation to related clauses.
* `out/conformance/matrix/evidence.csv` joins profile and requirement rows to file paths, observations, references and verdicts. The same claim may occur more than once. The snapshot links all supported and unresolved claims, plus selected regression evidence. It leaves the remaining regression claims in the register. A literal citation helps locate a test and does not establish that the test covers an entire requirement.

For a source check, use the [edition inventory](../../../doc/project/evidence/standard/README.md)
to find the originals and processed indexes in the RODAS archive. The
supplemental bookmark check requires Poppler's `pdftohtml`.

```bash
python3 _scripts/conformance-matrix.py --archive ../rodas-standards
```

The five standards-tools collections reported fresh indexes. The generator checked the node-file hashes, source identities and page references, the SOME/IP section text hash and requirement set, and the supplemental PDF hashes and numbered bookmarks. The offline and source-verified exports matched byte for byte. The follow-up also verified that a duplicate role, a missing receiver row for 00726 and a blank evidence field each fail the check. In separate checks, removing requirement `00931` and replacing a recorded index hash each caused verification to fail as expected.

## Which questions remain open?

| Claims | Evidence obtained | Missing evidence |
| --- | --- | --- |
| [mixed-012 and mixed-038](isotp.md) | Linux SocketCAN reproduced both target bytes, two filler values and reverse Flow Control. AUTOSAR CanTp describes the destination byte. | The complete ISO 15765-2:2024 §§10.3.4, 11.3.2 and 11.3.3 are needed to settle the mapping and filler permissions in that edition. |
| [radio-057 and radio-090](wireless.md) | Separate geographic axes agree with the area definition. Vanetza agrees with offsets 36–39 for the congestion field. | ETSI tables disagree about the second dimension and field position. |
| [radio-NV01](wireless.md) | The reported time is indefinite at exactly one hour to avoid wrapping to the current tick. | Clarification of the equality case in the DSRC TimeMark definition. |
| [radio-112](wireless.md) | The original amendment names the control-response rule, supporting the conditional 2 µs substitution. | Corrected 2024 cross-reference and an explicit triggering subtype check. |
| [radio-121](wireless.md) | Two orders reproduce the HE result. Only the high-first interpretation also matches the HT example. | A serial NGV vector identifying how the field indices map to polynomial input order. |

## Limits of the assessment

The [independent exchanges](interop.md) cover particular messages with Vanetza and the resource-selection stage with 5G-LENA. The Linux ISO-TP checks used kernel sockets on a virtual bus. No result validates physical signaling, general radio performance or driving safety.

A project-wide conformance percentage would require a decision on each applicable obligation for each claimed role and edition. The remaining work includes classifying individual obligations within each profile, licensed SAE and ISO references, IVIM exchanges with an independent station, coordinated network management and a freshness manager protocol, and broader PC5 scheduling, coding and propagation comparisons. The [profile rows](profiles.csv) specify the next observation for each area. The [automotive extension results](../../../plan/pending/automotive-network-extensions.md#implementation-results) provide additional scenario limits.
