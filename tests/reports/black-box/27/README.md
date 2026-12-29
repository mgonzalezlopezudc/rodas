# Vehicle network and facilities evidence

**Twelve independent file reviews cover 28 new claims.** All four previously untested assessments now have partial evidence. The strongest new result concerns Classical CAN. Both MACs and the upper indication retained every DLC from 8 to 15 for eight bytes in base and extended data frames. The [assessment guide](../../conformance/README.md) explains why that narrow condition is verified while timing services and most profile requirements remain partial.

The [execution record](executions.csv) contains 236 passing release checks and three passing debug checks. The release total comprises [all 222 native fixtures](native-release.jsonl) and 14 Python checks, including one static capacity-table comparison. A checker can run multiple scenarios. The three new native fixtures also passed in both modes with the CI package exclusions. Those repeats, exploratory PC5 wrap and gPTP debug runs, the live PLCA observation and dashboard controls are outside the totals. The [claim register](../../../quality/claims.csv) and [reviews](../../../quality/reviews.csv) identify each reviewed snapshot. The native release results combine an eight-worker run with a four-worker repeat of the first 32 completions after rebuilding the libraries. The later result replaces each repeated entry. The separate Vanetza exchange used the same fixture with external inputs and counts once. These are local results from a working tree based on `955f5232`, using OMNeT++ 6.5.0 and extended INET tree `39544ff9c850f9cfde76c44488a152466a370540`.

## Findings and boundaries

| Area | Observed result | Remaining work |
| --- | --- | --- |
| [CAN, ISO-TP and PLCA](../../conformance/wired-27.md) | Receive time survived 250 µs buffering. Transport length coding changed at 4096 bytes. A grant 1 ps early succeeded and one at expiry timed out. PLCA loss notifications shared a single hold deadline. | Physical sampling, live beacon loss and the normative treatment of reserved STmin values. |
| [End stations](../../conformance/tsn-27.md) | Distinct packet lengths distinguished 64 paths and eight queues. A burst lost only its middle packet at 10 Mbit/s and none at 25 Mbit/s. | Header classification, priority arbitration, credit accounting and simultaneous shaping. |
| [Clock selection](../../conformance/clock-27.md) | One slave changed ports on injected priority changes and expiry. Seven Follow_Up observations coincided with servo updates. | On-wire Announce, selection during an exchange and offset accuracy. |
| [PC5](../../conformance/pc5-27.md) | All 58 table entries matched fresh 5G-LENA queries. MCS changed both the chosen slot and the observed number of copies. | Other resource allocations and calibrated error curves. The table comes from the same reference model. |
| [AUTOSAR](../../conformance/autosar-27.md) | Two cluster bits expired separately. One peer delayed sleep. A new process resumed at counter 13 after a stored fence of 12. A unilateral key change produced four bad tags. | Multi-channel coordination, durable rollback protection, authenticated synchronization and key distribution. |
| [IVIM](../../../../examples/automotive/ivim/README.md#independent-station-and-geographic-applicability) | Moving a signed segment changed speed requests while preserving acceptance. Altered signatures and inconsistent station identities prevented acceptance. | A live external stack, general map matching and standardized security. |
| [CAM, DENM and CPM](../../conformance/facilities-27.md) | A fresh Vanetza exchange delivered all three return PDUs. Independent encoders matched the selected 26-, 54- and 65-byte facilities payloads. CPM came from a separate pedestrian run. | More containers and negative receiver traffic. The six changed-field controls exercise the comparison itself. |

## Reproducing the results

Use the [input hashes](inputs.sha256) at this snapshot and the [dependency groups](dependencies.csv) to identify the selected files behind each check. Load the extended INET, RODAS, SUMO and Simu5G environments and build both modes. The application checks use OpenSSL, PyCryptodomex 3.24.2, Pycrate 0.8.1 and asn1tools 0.169.0. From the repository root, run the following in Bash with `standards` set to the folder containing the ETSI ASN.1 modules described in the facilities comparison.

```bash
set -e
review=tests/reports/black-box/27
sha256sum --quiet -c "$review/inputs.sha256"
for mode in release debug; do
    mapfile -t files < <(awk -F, -v mode="$mode" '$1 == mode && $2 ~ /[.]test$/ && $2 !~ /Vanetza/ {print $2}' "$review/executions.csv")
    MODE="$mode" tests/run-test --jobs 2 --keep-going "${files[@]}"
done
while read -r file; do
    python3 "$file"
done < <(awk -F, '$1 == "release" && $2 ~ /[.]py$/ && $2 !~ /check_(cpm|facilities_peer|pc5_capacity_table)[.]py/ {print $2}' "$review/executions.csv")
python3 examples/automotive/perception/check_cpm.py "$standards"
python3 _scripts/conformance-matrix.py --inet-tree "$(git -C "$INET_ROOT" write-tree)"
```

For the remaining three checks, run the [Vanetza procedure](../../../protocol/itsg5/vanetza-interoperability.md) in release mode, retain its exchange directory for the [facilities comparison](../../conformance/facilities-27.md), then build the [native capacity probe](../../conformance/pc5-27.md) against the pinned 5G-LENA build.

The offline dashboard and the export checked against the standards indexes and PDFs were byte-identical. Synthetic native job records tested the importer with complete, incomplete, duplicate and failed inputs. Substituting a different INET tree invalidated affected release evidence. The synthetic checks are separate from the recorded native executions.
