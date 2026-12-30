# Review 29 · Vehicle networks and receiver behavior

**Sidelink control information moved from missing to partial.** The Mode 2 receiver now decodes selected fields of two SCI formats. A separate packing calculation agrees with the logged information bits. The [standards assessment](../../conformance/README.md) covers 225 conditions, with nine verified, 176 partial, five missing, nine optional and 26 unresolved. These counts describe the selected roles and conditions. They do not give a percentage of protocol compliance.

## What changed

| Area | Observed result | Remaining boundary |
| --- | --- | --- |
| [Automotive TSN](../../conformance/tsn-29.md) | Two-way VID admission, a decoder mismatch, 128 indexed paths, a 128/129-byte gate boundary, 1,024 multicast lookups and arbitration with queued traffic. | No serialized tag check, registration protocol, larger bridge qualification or all-port declaration. |
| [Clock synchronization](../../conformance/clock-29.md) | Port selection changed at 254 versus 255 hops and when the receiver appeared in a Path Trace. The maximum sampled error was 5 µs in the 250–350 ms window. | The window precedes failover. Full master selection, active Sync handover and per-port delay attribution remain open. |
| [Cellular PC5](../../conformance/pc5-29.md) | Four pool inputs, both SCI stages, service acceptance and rejection, and a 20 ms deadline. Eight separately tested simulator header examples agreed with 5G-LENA. | Restricted pool and bit layouts. The local service decision leaves PC5-S signaling missing. |
| [CAN and J1939](../../conformance/wired-29.md) | All 295 directed frame identifiers and payloads matched Linux. Indications followed arrivals by 50 µs on a clock offset by 200 µs. | No Linux timing comparison. The adopted SAE clauses are needed to resolve transport requirements and implement J1939 FD. |
| [AUTOSAR experiments](../../conformance/autosar-29.md) | Both channels slept only with paired readiness. A manager checkpoint restored nine authenticated decisions while changed and replayed records failed. | Shared coordination and an externally configured record. Distributed coordination and manager transport remain open. |
| [ITS facilities](../../conformance/facilities-29.md) | With a common root, revoking the subject key blocked updates on the selected receiver. Replacement allowed cancellation before expiry. | Scheduled synthetic credentials and requested speed, without live certificate distribution or motion validation. |

The [physical-layer roadmap](../../conformance/physical-roadmap.md) defines separate electrical comparisons for 10BASE-T1S, 100/1000BASE-T1 and FlexRay. The [seven open questions](../../conformance/questions-28.md) retain their previous evidence requirements. The [earlier endpoint declaration](../../conformance/pcs-28.md) describes its original configuration.

## Execution evidence

Seven independent [file reviews](../../../quality/reviews.csv) cover 19 new [regression claims](../../../quality/claims.csv). All 224 native fixtures passed in [release](native-release.jsonl) and [debug](native-debug.jsonl) without skips. Each mode combined the original 223 fixtures with a separate run of the multicast table fixture. The [execution inventory](executions.csv) also includes 21 release checkers and one additional debug execution of the new PC5 checker. Each checker counts once per mode, giving 470 recorded executions.

The following checks are outside that count.

* The Python unit suites ran 110 tests. The shared quality register also contains a separate fleet runner change. Its four claims are excluded from the 19 above.
* An isolated release build against stock INET 4.8.0 at `d32fbda99f64004f9797f40da6626b1b390cf033` passed the multicast fixture and all four IVIM revocation cases. An earlier IVIM attempt with an older library failed. The fresh build used the reviewed source and the stock library path was verified.
* The Linux virtual CAN repeat, native 5G-LENA comparison and Pycrate pool encoding used the commands in the linked protocol reports. A local SCI round-trip probe checked 20,416 first-stage combinations and 65,536 second-stage values, including rejection of altered bit counts. A round trip through one codec cannot establish its field order independently.
* In separate sensitivity runs the checkers rejected an abort reason changed from 5 to 3, a 1 ns shift of the first class 6 departure, a flipped final SCI 2-A bit and missing port 2 Announce frames during the failover case.
* The dashboard importer accepted a complete synthetic native job and rejected a missing fixture, a duplicate, a failing exit and a stale digest. Substituting a different INET tree invalidated release evidence.

## Reproduction

The working tree was based on `403b4d308c23f9c815d99dd1490a1226602653ef`. The [input manifest](inputs.sha256) identifies the files in the review. The [dependency groups](dependencies.csv) associate selected inputs with executions. They exclude external binaries and toolchains. Earlier reviews retain their own snapshots.

Load OMNeT++ 6.5.0, extended INET tree `39544ff9c850f9cfde76c44488a152466a370540`, RODAS, SUMO and Simu5G. Build both modes with OpenSSL 3 available. The application checks use PyCryptodomex 3.24.2, Pycrate 0.8.1 and asn1tools 0.169.0. Run the following in Bash from the repository root.

```bash
set -e
review=tests/reports/black-box/29
sha256sum --quiet -c "$review/inputs.sha256"
mapfile -t files < <(awk -F, '$1 == "release" && $2 ~ /[.]test$/ {print $2}' "$review/executions.csv")
for mode in release debug; do
    MODE="$mode" OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials' \
        tests/run-extended --wired-ned --reuse-probe-rules --reuse-launcher --jobs 5 --batch-generate --keep-going "${files[@]}"
done
while read -r file; do
    python3 "$file"
done < <(awk -F, '$1 == "release" && $2 ~ /[.]py$/ {print $2}' "$review/executions.csv")
python3 tests/misc/cellular/check_pc5_29.py --mode debug
make check-python
python3 _scripts/conformance-matrix.py --inet-tree "$(git -C "$INET_ROOT" write-tree)"
```
