# RODAS conformance by profile

The [matrix](../../../../tests/reports/conformance/README.md) contains **227 assessments**. Each appears once, including entries that cite several [editions](../standard/index.md). Counts describe the selected register. Different projects use different units, so these totals cannot measure relative compliance.

| Dimension | Register counts |
| --- | --- |
| Applicability | optional 9 · selected 192 · undetermined 26 |
| Sources | pinned 166 · unassigned 5 · unpinned 56 |
| Evidence | claim 217 · none 10 |
| Execution | recorded 217 · unlinked 10 |
| Verdict | missing 4 · partial 174 · unassessed 35 · verified 14 |

A recorded execution means at least one linked claim has a fixture in matrix history. Inspect the matrix for build, input changes and result. A claim can be a regression check. An unresolved row can reflect limited source access or uncertain applicability.

Selected means the register addresses that behavior within its stated scope. A pin identifies the archived edition. Unlinked means this report has no matching run record. Missing denotes an absent or unexposed capability. Unassessed preserves an open verdict, including rows outside the selected profile.

## Verification depth

| Profile | Scope | Target | Achieved |
| --- | --- | --- | --- |
| [SOME/IP-TP](depth.md#someip-tp) | AUTOSAR FO R22-11 UDP segmentation and reassembly | edge | undeclared |
| [ISO-TP](depth.md#iso-tp) | ISO 15765-2:2024 Classical CAN and CAN FD endpoints | edge | undeclared |
| [Classical CAN and CAN FD](depth.md#can) | ISO 11898-1:2024 controller and shared bus | edge | undeclared |
| [FlexRay TT-D](depth.md#flexray) | Protocol 3.0.1 startup and clock correction | dynamics | undeclared |
| [Automotive TSN](depth.md#tsn) | IEEE 802.1DG-2025 bridge and end stations plus separate 802.1CB-2017 stream recovery | edge | undeclared |
| [PC5](depth.md#pc5) | 3GPP Release 16 sidelink selection and SCI encoding | core | undeclared |

Each [declaration](depth.csv) applies only to its [documented scope](depth.md). Record the target before a pass. An achieved level requires catalog coverage and the observations specified for that level. A failing run can contribute to depth. A passing example alone cannot establish it.

| Level | Evidence needed within the declared scope |
| --- | --- |
| 1 Survey | Identify editions and map the model claims, including obsolete claims. |
| 2 Core | Catalog all mandatory normal paths and boundaries. Run each check and record a verdict. |
| 3 Edge | Cover all mandatory statements, including prohibitions, with fault and negative checks. |
| 4 Dynamics | Cover timers and control loops with explicit tolerances and appropriate measurements. |
| 5 Complete | Cover all options and states, with no unverified behavior left in scope. |

## Register breakdown

The group follows the local register. Run links count rows with at least one matching record. The last column preserves local classifications.

| Group | Rows | Selected | Run links | Local status |
| --- | ---: | ---: | ---: | --- |
| ACF | 1 | 0 | 1 | unresolved 1 |
| AUTOSAR CanTp subset | 6 | 6 | 6 | partial 5 · verified 1 |
| Automotive Ethernet | 4 | 4 | 3 | missing 2 · partial 2 |
| Automotive TSN | 12 | 7 | 11 | optional 5 · partial 7 |
| BTP | 2 | 2 | 2 | partial 2 |
| CAM | 4 | 4 | 4 | partial 4 |
| CAN | 5 | 5 | 5 | partial 5 |
| CAN FD | 7 | 6 | 6 | optional 1 · partial 4 · verified 2 |
| CAN XL | 8 | 7 | 7 | optional 1 · partial 6 · verified 1 |
| CPM | 4 | 4 | 4 | partial 4 |
| CanNm | 2 | 2 | 2 | partial 2 |
| CanTp | 1 | 1 | 1 | partial 1 |
| Classical CAN | 5 | 5 | 5 | partial 3 · verified 2 |
| DENM | 3 | 3 | 3 | partial 3 |
| DoIP | 1 | 1 | 1 | partial 1 |
| E2E | 1 | 1 | 1 | partial 1 |
| FlexRay | 4 | 4 | 4 | partial 4 |
| FlexRay TT-D | 9 | 9 | 9 | partial 8 · verified 1 |
| FlexRay electrical layer | 2 | 2 | 1 | missing 1 · partial 1 |
| GeoNetworking | 3 | 1 | 3 | partial 1 · unresolved 2 |
| ISO-TP | 42 | 31 | 40 | optional 1 · partial 29 · unresolved 10 · verified 2 |
| ITS-G5 | 2 | 2 | 2 | partial 2 |
| IVIM | 3 | 3 | 3 | partial 3 |
| J1939 | 2 | 0 | 1 | unresolved 2 |
| J1939 Classical | 4 | 0 | 4 | unresolved 4 |
| J1939 FD | 1 | 1 | 0 | missing 1 |
| J1939 diagnostics | 1 | 0 | 1 | unresolved 1 |
| J1939 network management | 1 | 0 | 1 | unresolved 1 |
| LIN | 2 | 2 | 2 | partial 2 |
| MAPEM | 1 | 1 | 1 | partial 1 |
| NGV | 2 | 0 | 2 | unresolved 2 |
| NR Uu | 1 | 0 | 1 | unresolved 1 |
| OCB | 5 | 5 | 5 | partial 5 |
| PC5 | 12 | 11 | 11 | partial 9 · unresolved 1 · verified 2 |
| SOME/IP | 2 | 2 | 2 | partial 2 |
| SOME/IP-SD | 6 | 6 | 6 | partial 6 |
| SOME/IP-TP | 36 | 35 | 36 | optional 1 · partial 33 · verified 2 |
| SPATEM | 2 | 1 | 2 | partial 1 · unresolved 1 |
| SREM/SSEM | 1 | 1 | 1 | partial 1 |
| SecOC | 1 | 1 | 1 | partial 1 |
| Shared CAN MAC/PCS | 7 | 7 | 7 | partial 6 · verified 1 |
| TSN | 2 | 2 | 2 | partial 2 |
| TSN reliability | 2 | 2 | 2 | partial 2 |
| TSN synchronization | 2 | 2 | 2 | partial 2 |
| UDS | 1 | 1 | 1 | partial 1 |
| UdpNm | 1 | 1 | 1 | partial 1 |
| VAM | 1 | 1 | 1 | partial 1 |

## Source gaps

Publisher pages identify editions. Full originals are still needed for these clause checks.

| Edition | Assessments | Review after acquisition |
| --- | ---: | --- |
| [iso/15765-2-2024](https://www.iso.org/standard/84211.html) · [rows](../standard/iso/15765-2-2024/requirements.csv) | 42 | Check addressing and padding in 10.3.4 and 11.3.2–11.3.3 and confirm the two bounded transport verdicts against 9.6.4.3 and 9.8. |
| [sae/j1939-21-202205](https://saemobilus.sae.org/standards/j193921_202205-data-link-layer) · [rows](../standard/sae/j1939-21-202205/requirements.csv) | 4 | Locate the Classical transport provisions for BAM and directed transfer including connection abort. |
| [ieee/802.3cg-2019](https://standards.ieee.org/ieee/802.3cg/7308/) · [rows](../standard/ieee/802.3cg-2019/requirements.csv) | 3 | Check Clause 148 coordination and management separately from the Clause 147 PHY. |
| [iso/ts-19321-2020](https://www.iso.org/standard/76974.html) · [rows](../standard/iso/ts-19321-2020/requirements.csv) | 3 | Check the IVI structure and geographic applicability against the 2020 dictionary referenced by the profile. |
| [ieee/802.3-2022](https://standards.ieee.org/ieee/802.3/10422/) · [rows](../standard/ieee/802.3-2022/requirements.csv) | 1 | Identify the PHY requirements for 100BASE-T1 and 1000BASE-T1 in Clauses 96 and 97. |
| [sae/j1939-22-202107](https://saemobilus.sae.org/standards/j1939-22_202107-fd-data-link-layer) · [rows](../standard/sae/j1939-22-202107/requirements.csv) | 1 | Review the historical July 2021 FD transport profile before considering a newer revision. |
| [sae/j1939-73-202412](https://saemobilus.sae.org/standards/j193973_202412-application-layer-diagnostics) · [rows](../standard/sae/j1939-73-202412/requirements.csv) | 1 | Locate DM1 lamp and diagnostic trouble code provisions for single and multipacket broadcasts. |
| [sae/j1939-81-202504](https://saemobilus.sae.org/standards/j193981_202504-network-management) · [rows](../standard/sae/j1939-81-202504/requirements.csv) | 1 | Check NAME arbitration and reassignment in the cited April 2025 edition. |

**ISO 15765-2:2024 · 9.6.4.3 Tables 17 and 18** has a bounded verified result (mixed-035) without a pinned original. The selected sender traces include the initial value and wrap with literal expected order. The receiver's negative paths have a separate row.

**ISO 15765-2:2024 · 9.8 and Figure 11** has a bounded verified result (mixed-039 mixed-020) without a pinned original. Two selected transfers compare exact upper-layer bytes and require one delivery after final CF reception. Concurrent reception and upper primitive behavior are separate concerns.

References without an assigned standard edition include IEEE 1722, SAE J1939-21, SAE J1939-81, Simu5G 1.9.0, TR 37.885. See the [selection notes](depth.md#references-that-need-a-decision).

## Reproduce

From the project checkout, use the shared tool to check this summary and export one row per register entry into a new CSV. The command uses local evidence without starting a simulation. Refresh this page with `--write` after reviewing changes.

```sh
../standards-tools/bin/standards-conformance . --export out/conformance-register.csv
```
