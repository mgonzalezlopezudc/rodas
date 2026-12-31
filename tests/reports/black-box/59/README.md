# Review 59 · Cross-protocol assessment

**219 of 228 assessments have fresh execution evidence.** Fifteen bounded
conditions are verified. The remaining verdicts are 174 partial, 26
unresolved, nine optional and four missing. Of the 193 selected assessments, 190 have
a linked run. The three without one cover J1939 FD, the FlexRay
transceiver and full-duplex single-pair Ethernet. The fourth missing
role has an offline experiment below the required electrical observation
boundary. Neither execution counts nor
the number of archived editions measure whole-protocol conformance.

An independent review checked the source assignments, coverage totals
and depth decisions. It identified three clock claims whose latest runs
predated this series. The [additional five-scenario replay](../../../../examples/automotive/backbone/check_clock29.py)
passed. All 400 claims linked directly to a role now have a current
fixture invocation. The review also traced the foreign event ID control
to both 00738 and 00751. Two verified ISO-TP observations, sequence rollover
and final delivery, still require confirmation against ISO 15765-2:2024.

## Verification depth

Apply the [shared criteria](../../../../doc/project/evidence/conformance/status.md#verification-depth)
to the declared scope of each profile. Survey requires identifying the
editions and mapping model claims, including obsolete claims. A profile
can have verified observations while its overall depth remains undeclared.

| Profile and target | Achieved | Reason and next decision |
| --- | --- | --- |
| SOME/IP-TP · Edge | Survey | [All 35 identifiers](../48/README.md) map to 36 role rows and 25 directly linked claims. The other SOME/IP claims concern service discovery, stream framing, subscriptions or application RPC. No obsolete TP claim was identified in the active register. Complete the independent normal-path and boundary decisions before Core. |
| Classical CAN and CAN FD · Edge | Undeclared | The sampled receiver and frame checks cover selected roles. Reconcile all controller and bus claims, including shared and historical cases, with ISO 11898-1:2024. Separate other frame formats. |
| ISO-TP · Edge | Undeclared | The complete ISO edition is absent. Resolve the normative WAIT roles and address, padding and service conditions. Keep the separately sourced CanTp observations distinct. |
| FlexRay TT-D · Dynamics | Undeclared | The statement catalogs and new cycle traces do not reconcile every startup and correction claim against its applicable configuration. Check pair selection and correction with independent loss and restoration traces. |
| Automotive TSN · Edge | Undeclared | Align bridge and endpoint options with their conformance statements. Separate 802.1CB recovery and 802.1AS timing from 802.1DG capability claims. |
| PC5 · Core | Undeclared | Reconcile the selected Release 16 procedures against the simulator fields and the remaining feedback differences. A capacity comparison cannot qualify scheduling. |

## Where to continue

1. Use [the inventory](../46/README.md) to review the 122 supported claims
   with literal citations but no direct role row. Of 52 partial
   assessments supported only by regression tests, prioritize the 46 with
   pinned originals.
2. Resolve [the source decisions](../47/README.md). Eight absent originals
   affect 58 assessments. IEEE 1722, TR 37.885 and the Uu procedures still
   need explicit scope. The seven [open claim questions](../../conformance/questions-28.md)
   remain separate.
3. Obtain an FD reference exchange and measured electrical traces before
   closing the [J1939 FD](../57/README.md) and [physical-layer](../58/README.md)
   gaps. The current model studies establish no hardware qualification.

## Evidence by review

[45 · Executions and dependencies](../45/README.md) ·
[46 · Feature inventory](../46/README.md) ·
[47 · Sources](../47/README.md) ·
[48 · Check designs](../48/README.md) ·
[49 · SOME/IP-TP](../49/README.md) ·
[50 · CAN](../50/README.md) ·
[51 · ISO-TP](../51/README.md) ·
[52 · FlexRay](../52/README.md) ·
[53 · TSN](../53/README.md) ·
[54 · PC5](../54/README.md) ·
[55 · AUTOSAR](../55/README.md) ·
[56 · ITS-G5](../56/README.md) ·
[57 · J1939](../57/README.md) ·
[58 · Physical layer](../58/README.md)
