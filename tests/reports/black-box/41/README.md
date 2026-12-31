# Review 41 · AUTOSAR transport, diagnostics and network management

The transport, diagnostic and coordination checks exercise separate
boundaries. A correct Flow Control address cannot establish the validity
of a diagnostic response or a network shutdown.

* **CanTp.** The [extended Flow Control fixture](../../../protocol/isotp/ExtendedFlowStatus.test)
  in [Review 38](../38/executions.csv) checks the first returned data byte
  for CTS, WAIT and overflow. The configured target is 0x33 or 0x77 even
  though the inbound transfer is addressed to 0x55. The existing verified
  scope is [SWS_CanTp_00283](../../../../doc/project/evidence/standard/autosar/cantp-r24-11/requirements.csv)
  for that byte. The RODAS sender WAIT budget is a separate model decision.
* **DoIP and UDS.** The [diagnostic fixture](../../../unit/DiagnosticWire_1.test)
  exercises routing activation and one outstanding transaction. Pending data,
  unrelated responses and incomplete data cannot stand in for the expected
  read result. Multiple simultaneous connections and competing requests
  still need a separate oracle.
* **CanNm.** The [two-coordinator scenario](../../conformance/autosar-30.md)
  distinguishes both nodes becoming ready from a missing release and
  withdrawal. In the nominal case the two Prepare Sleep times are 44.240
  and 48 ms and Bus Sleep follows at 54.240 and 58 ms. This fixed membership
  scenario leaves stale announcements after partition open.
* **Freshness and E2E.** The [checkpoint controls](../../conformance/autosar-28.md)
  accept 1–9, reject replay and continue with 10–18. The [distributed checker](../../../../examples/automotive/authentication/check_sync30.py)
  distinguishes valid, absent, altered and replayed records. The
  [protection fixture](../../../unit/E2eProtection_1.test) separately compares
  three first-counter CRC vectors.

The linked [management and reservation runs](../34/executions.csv) and
[transport executions](../38/executions.csv) are counted once at their
original review. This pass retains the existing verdicts. Next combine
an interrupted transfer with a readiness withdrawal and check both the
diagnostic outcome and the first subsequent wake request.

[Commands and outcomes](executions.csv) · [Dependencies](dependencies.csv) ·
[Input hashes](inputs.sha256) · [Reproduction](../34/README.md)
