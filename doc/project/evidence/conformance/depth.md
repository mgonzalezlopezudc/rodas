# RODAS verification depth

The [assessment matrix](../../../../tests/reports/conformance/README.md)
records the role, condition, evidence and limits of each assessment. It
declares no project-wide depth target or achieved level. For a new pass,
choose a profile, name the editions and options, then record the intended
depth before selecting fixtures. Use the [common levels](status.md#verification-depth)
to judge the finished pass against both the catalog and its run records.

For example, the [ISO-TP assessment](../../../../tests/reports/conformance/vehicle.md#iso-tp-and-the-autosar-cantp-subset)
has bounded verification for sequence wrap and reassembly. Neither
observation establishes coverage of every mandatory transport mechanism.
Consult the [source gaps](status.md#source-gaps) before qualifying a new pass.

## Assessment priorities

The [targets](depth.csv) apply to the roles below. Since the [earlier assessment](../../../../tests/reports/black-box/59/README.md),
SOME/IP-TP has reached Edge. Classical CAN and CAN FD share a Survey assessment, and FlexRay TT-D has reached Survey. Other profiles have no assigned target.

### SOME/IP-TP

The [feature map](../protocol/someip-tp/features.md) traces all 36 transport
rows and their active claims. [Core](../../../../tests/reports/black-box/64/README.md) covers the codec, assembler, UDP response harness and production wheel notifications. Session allocation applies to the wheel publisher. The library covers concurrent peers and multiple message IDs. Consult the [AUTOSAR FO R22-11 transport register](../../../../tests/reports/conformance/someip.csv).
[Edge](../../../../tests/reports/black-box/69/README.md) adds all 256 type
octets, all supported aligned spans, reserved-bit combinations, high offsets,
incomplete headers and overlapping writes in both directions. The original
unicast roles still apply. The checks distinguish default replacement from
optional cancellation. The wider safety of malformed-input handling remains open.

### ISO-TP

The [15-fixture replay](../../../../tests/reports/black-box/67/README.md) keeps simulator timing separate from the open ISO requirements. Before qualifying the [Classical and FD transfers](../standard/iso/15765-2-2024/requirements.csv),
obtain the complete 2024 edition. Resolve extended addressing and padding,
then exercise length transitions, Flow Control, wrong sequence numbers and
timeouts in both directions. Exclude experimental XL transport and keep the
AUTOSAR CanTp subset separate.

### CAN

[Survey](../../../../tests/reports/black-box/70/README.md) maps 169 applicable
claims, including 23 with only part of the claim in scope. [Review 74](../../../../tests/reports/black-box/74/README.md) adds the
extended Classical and FD contest and maps outstanding Core paths by role.
[Five more contests](../../../../tests/reports/black-box/78/README.md) cover base FDF, cross-width SRR and IDE, the last extended identifier bit and extended RTR.
[Secondary sample timing](../../../../tests/reports/black-box/79/README.md) covers an interior FD discrepancy, and [frame validity](../../../../tests/reports/black-box/82/README.md) covers both FD formats with BRS set at every legal DLC.
[Passive transitions](../../../../tests/reports/black-box/84/README.md) cover both error counters and unequal receiver delays. [Local feedback](../../../../tests/reports/black-box/89/README.md) covers the CRC delimiter boundary. [Unequal propagation](../../../../tests/reports/black-box/90/README.md) reverses delivery order on two receiver grids. [Review 94](../../../../tests/reports/black-box/94/README.md) enables local sampling for simultaneous Classical base bids. [Review 98](../../../../tests/reports/black-box/98/README.md) checks tied bids and shutdown. [Review 99](../../../../tests/reports/black-box/99/README.md) covers extended identifiers, mixed formats and bounded positive phase corrections. Check negative corrections and drift through withdrawal.
The [remote arbitration review](../../../../tests/reports/black-box/65/README.md) covers equal base identifiers. For [ISO 11898-1:2024](../standard/iso/11898-1-2024/requirements.csv),
compare base and extended frame encodings and controller decisions during
arbitration, error confinement and restart. Inject errors on one receiver
while observing the others. Exclude CAN XL, FD Light and electrical limits.

### FlexRay

[Survey](../../../../tests/reports/black-box/68/README.md) maps 72 startup and correction claims, including accelerated model controls. Use the [TT-D catalog](../standard/flexray/protocol-3.0.1/catalog.md) to
trace startup and synchronization through channel loss and recovery.
[Review 71](../../../../tests/reports/black-box/71/README.md) adds three claims
for signed channel differences, missing pairs and the resulting clock grid.
[Review 75](../../../../tests/reports/black-box/75/README.md) tests eight IDs
at +100 ppm across the positive rate limit. [Review 81](../../../../tests/reports/black-box/81/README.md) extends the check to both signs. [Review 80](../../../../tests/reports/black-box/80/README.md) follows a receiver through two oscillator changes against two nominal senders.
[Review 85](../../../../tests/reports/black-box/85/README.md) probes three macrotick boundaries during alternating channel loss at each fixed drift. [Review 91](../../../../tests/reports/black-box/91/README.md) combines two oscillator steps with a six-cycle outage and unequal restored channel differences. [Review 95](../../../../tests/reports/black-box/95/README.md) crosses passive and halt thresholds during drift changes with three sync IDs. [Review 100](../../../../tests/reports/black-box/100/README.md) checks both startup range limits using wire arrivals at nominal clock frequency. Combine these cases with drift. Electrical qualification remains separate.

### TSN

The [amendment assessment](../../../../tests/reports/conformance/tsn-amendments.md) separates opt-in vector recovery from the default merger and identifies remaining timing and mask coverage gaps.

Assess [bridge and end-station roles](../standard/ieee/802.1dg-2025/requirements.csv)
with simultaneous streams, incorrect tags and policing boundaries. For the
separate [802.1CB profile](../standard/ieee/802.1cb-2017/requirements.csv),
[Review 87](../../../../tests/reports/black-box/87/README.md) covers late copies across a path interruption. [Review 92](../../../../tests/reports/black-box/92/README.md) checks wrap and Individual timer reloads at the merger input. [Review 96](../../../../tests/reports/black-box/96/README.md) checks timeout ordering and wrap through R-tag decoding after tag protocol identification. [Review 101](../../../../tests/reports/black-box/101/README.md) exercises two compound streams through an Ethernet MAC. Add nonadjacent duplicates and VLAN tags. Exclude optional scheduled transmission
and frame preemption from this pass.

### PC5

The [provisioning assessment](../../../../tests/reports/conformance/pc5-provisioning.md) separates local selection from acquisition of a pool through network signalling and changes in coverage.

[Review 88](../../../../tests/reports/black-box/88/README.md) applies scripted changes to the common time map. [Review 93](../../../../tests/reports/black-box/93/README.md) gates resource selection on decoded coverage observations and matching bitmap slices. [Review 97](../../../../tests/reports/black-box/97/README.md) adds direct SIB12 and RRCReconfiguration inputs with area-scoped reuse. [Review 102](../../../../tests/reports/black-box/102/README.md) changes receive monitoring independently of the dedicated transmit map and exercises exceptional selection during scripted sensing gaps. For the Core target, check the selected resource pool, sensing exclusions
and sidelink control information (SCI) fields against
[TS 38.214 V16.11.0](../standard/3gpp/ts-38214-v16.11.0/requirements.csv)
and [TS 38.212 V16.14.0](../standard/3gpp/ts-38212-v16.14.0/requirements.csv).
Use boundary vectors and observe receiver interpretation. Propagation and
service establishment are outside this scope.

## References that need a decision

The [ACF assessment](../standard/selection.md#acf-gateway) selects IEEE
1722-2025 for TSCF version 0 and ACF_CAN. The [bindings](../standard/bindings.csv)
still leave TR 37.885 undated. Select a revision before checking PC5
propagation. The two J1939 summary rows use the same dated targets
as their detailed transport and network management assessments. The
licensed sources remain outstanding.
Simu5G 1.9.0 identifies a simulator. Specify the modeled radio procedures
and their governing release before assigning standards.

## Adding an original

Place the authorized original under `../rodas-standards/source/<organization>/`.
Check the publisher, revision and complete document before indexing it.
Use the shared processor to build a fresh organization index under `out/`
and check the new edition alongside the existing documents. Preserve the
previous index until the replacement passes. Record its manifest, document
ID and original digest in the edition's `sources.csv`, then remove the
corresponding row from [missing sources](../standard/missing-sources.csv).
Run the [archive and matrix checks](../standard/README.md#reproduce-the-inventory)
and review the affected clauses. A new source file alone leaves verdicts unchanged.
