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
Next, cover the base FDF sample and the cross-width identifier boundaries.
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
at +100 ppm across the positive rate limit. For Dynamics, check the negative
limit and follow convergence after a change in oscillator rate. Electrical qualification remains separate.

### TSN

The [amendment assessment](../../../../tests/reports/conformance/tsn-amendments.md) separates opt-in vector recovery from the default merger and identifies remaining timing and mask coverage gaps.

Assess [bridge and end-station roles](../standard/ieee/802.1dg-2025/requirements.csv)
with simultaneous streams, incorrect tags and policing boundaries. For the
separate [802.1CB profile](../standard/ieee/802.1cb-2017/requirements.csv),
observe identification and duplicate elimination across sequence wrap,
differential delay and a failed path. Exclude optional scheduled transmission
and frame preemption from this pass.

### PC5

The [provisioning assessment](../../../../tests/reports/conformance/pc5-provisioning.md) separates local selection from acquisition of a pool through network signalling and changes in coverage.

For the Core target, check the selected resource pool, sensing exclusions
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
