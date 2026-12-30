# Review 30 · Handover, signaling and vehicle networks

The [assessment](../../conformance/README.md) now records **12 verified conditions out of 227 assessed**. One existing condition moved from partial to verified and two new ones have direct byte-level evidence. A broader PC5 service condition moved from missing to partial. The remaining totals are 176 partial, four missing, nine optional and 26 unresolved. These counts describe the selected observations. They cannot establish a compliance percentage for the standards.

## What changed

| Question | Evidence and limit |
| --- | --- |
| Which address comes first in extended Flow Control? | [Two destinations and three statuses](../../conformance/wired-30.md) verify the extended N_TA branch. Linux also reproduced seven J1939 frames, leaving SAE interpretation open. |
| Which PC5 fields are independently checked? | [Two-resource SCI leading fields and three signaling layouts](../../conformance/pc5-30.md) have literal vectors. The simulator still sends one resource at a time and uses local signaling. |
| Can a bridge direct many distinct streams? | [Five and ten ports](../../conformance/tsn-30.md) passed staggered checks at 192 and 256 gates. Separate captures cover two VLAN tags and multicast membership changes. |
| Can the receiver switch during synchronization? | [Path Trace, peer delay and interrupted pairs](../../conformance/clock-30.md) show when the selected port and servo observations change. Clock error between samples remains open. |
| Does information sent by one controller change another's behavior? | [Shutdown readiness and authenticated synchronization](../../conformance/autosar-30.md) exercise two CAN controllers and a separate CAN FD manager. [Signed revocations](../../conformance/facilities-30.md) affect two receivers using synthetic credentials. |
| Can an ideal channel recover captured data? | [Waveform replay](../../conformance/physical-30.md) compares 30,720 off-edge voltage samples against ngspice. Electrical qualification still needs final-edition limits and reference measurements. |

## Execution evidence

All 225 native fixtures passed in [release](native-release.jsonl) and [debug](native-debug.jsonl) with no skips. The [inventory](executions.csv) also records 30 release checkers and two debug PC5 checkers, for **482 successful executions**. A checker counts once per mode regardless of the number of internal configurations. The [11 independent file reviews](../../../quality/reviews.csv) cover 18 new regression claims and three supported [claims](../../../quality/claims.csv).

Native jobs used the extended builds before the last selector changes. No native fixture selected the two-source clock experiment. All five affected clock checkers ran again on the final release build, and the three supplementary handover schedules ran in both builds. A rapid return during request transmission originally triggered a missing-start error. A separate regression caught a 12.49 µs drift when discarding the learned grandmaster rate. The corrected selector abandons obsolete exchanges and retains the rate estimate until a new measurement updates it. That estimate may be stale if the sources differ.

The following checks are outside the execution count.

* Six Python unit suites ran 113 tests, including the three waveform tests.
* Linux CAN_J1939 on a fresh virtual bus reproduced the saved diagnostic traffic. A standalone probe exercised all 256 PQI octets against the defined ranges for the optional signaling profile. Review identified spare value 7 in the first signaling fixture. The serialized fixture now uses 21 and 22.
* In separate runs the checkers rejected an altered VLAN identifier, a changed diagnostic byte, a missing servo series, an 11 µV perturbation at the junction and an ACCEPT with a changed PQI.
* The matrix importer rejected incomplete, duplicate, failing and stale native records. Substituting another INET tree invalidated release evidence. Offline and source-checked exports agreed.

## Reproduction

The runs began on `98b419fe`. An independent build-tools change landed as `7d29f411` during the review. The [input manifest](inputs.sha256) identifies the reviewed files. The [dependency groups](dependencies.csv) track selected inputs per run, excluding external binaries and toolchains. Earlier reviews retain their own snapshots.

Load OMNeT++ 6.5.0, extended INET tree `39544ff9c850f9cfde76c44488a152466a370540`, RODAS, SUMO and Simu5G. Build both modes with OpenSSL 3 available. The application checks used PyCryptodomex 3.24.2, Pycrate 0.8.1, asn1tools 0.169.0 and ngspice 45.2. Run the following in Bash from the repository root.
```bash
set -e
review=tests/reports/black-box/30
sha256sum --quiet -c "$review/inputs.sha256"
mapfile -t files < <(awk -F, '$1 == "release" && $2 ~ /[.]test$/ {print $2}' "$review/executions.csv")
for mode in release debug; do
    MODE="$mode" OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials' \
        tests/run-extended --wired-ned --reuse-probe-rules --reuse-launcher --jobs 4 --batch-generate --keep-going "${files[@]}"
done
while read -r file; do
    python3 "$file"
done < <(awk -F, '$1 == "release" && $2 ~ /[.]py$/ {print $2}' "$review/executions.csv")
python3 tests/misc/cellular/check_pc5_30.py --mode debug
python3 tests/misc/cellular/check_pc5_messages.py --mode debug
make check-python
python3 _scripts/conformance-matrix.py --inet-tree "$(git -C "$INET_ROOT" write-tree)"
```
