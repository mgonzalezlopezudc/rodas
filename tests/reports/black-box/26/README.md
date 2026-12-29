# Receiver behavior and standards evidence

**Eight independent reviews cover 19 new claims.** The most consequential differences appeared when a transfer was interrupted. The simulated ISO-TP receiver preserved a message that Linux did not deliver, while two PC5 simulators scheduled feedback at different times for the same data slots. Both comparisons depend on the receiver profile and the applicable edition.

The [review register](../../../quality/reviews.csv) records a separate black-box assessment of each new file against its [claims](../../../quality/claims.csv). The [execution inventory](executions.csv) contains 41 passing release fixtures and 14 passing debug fixtures. These are focused runs. A fixture may exercise multiple configurations. The four new native files passed in both modes and the four new Python scenario checkers passed in release. The [input hashes](inputs.sha256) identify selected inputs and records for the working tree based on `184ab0bc`. The builds used OMNeT++ 6.5.0 and extended INET tree `39544ff9c850f9cfde76c44488a152466a370540`.

## What changed?

| Area | Observation | Remaining question |
| --- | --- | --- |
| [ISO-TP and CanTp](../../conformance/isotp-next.md) | Six interrupted transfers retained the original data. Two additional padded profiles rejected short frames. [SocketCAN](socketcan.csv) responded differently to several inputs. | How does the full ISO edition specify the effect of each interruption on an active transfer? |
| [PC5](../../conformance/pc5-next.md) | All eight RODAS feedback slots agreed with the Release 16 enumeration. The native 5G-LENA method differed in six because of how it counts pool slots and applies the gap. | How should a resource-dependent transport block and coding model replace the configured capacity and threshold? |
| [IVIM](../../conformance/ivim-next.md) | Independent decoding recovered selected fields from four publisher messages per run. Only the allowlisted station influenced the speed request. | Can an independent station exchange and authenticate these messages under an agreed security profile? |
| [AUTOSAR](../../conformance/autosar-next.md) | Nine CAN confirmations became nine timeouts when acknowledgment was absent. The peers observed sleep readiness, cancellation and multicast delivery. After a simulated crash the secured sender skipped freshness values 6–8 and the receiver accepted all nine commands. | Distributed shutdown, cluster timers, durable storage and external synchronization remain open. |
| [CAN XL](../../conformance/can-next.md) | The losing Classical transmitter reported arbitration loss at 20 µs. A separate receiver recorded 156 sample offsets and indicated a form error in the fault run. | Separate sampled detection from earlier bus validation. |
| [FlexRay](../../conformance/flex-next.md) | A change of 25 ns on either side of the quiet deadline distinguished restart from expiry. | The simultaneous collision avoidance symbol is a model observation. The action point remains separately timed. |
| [TSN](../../conformance/tsn-next.md) | Two timeout counts shifted primary clock loss by 125 ms. Moving an arrival across either gate edge by two picoseconds reversed admission. | Exact equality and independent clock selection remain open. |

The focused runs also exercised CAN bus-off recovery, FlexRay synchronization and passive recovery, backbone scheduling and policing. Separately, the replication scenario delivered sample identifiers 1–13 once each and the merger discarded six duplicates. This last result used the replication checks from [the communications driver](../../../../examples/automotive/check_communications.py) in isolation. It is excluded from the fixture totals, as are the [PC5 comparison runs](../../conformance/pc5-next-observations.json) and the Linux recorder.

## Reproduce the checks

After loading the extended build environment, build release and debug libraries and install Pycrate 0.8.1 and PyCryptodomex 3.24.2 for the application checks. Run from the repository root.

```bash
sha256sum --quiet -c tests/reports/black-box/26/inputs.sha256
for mode in release debug; do
    mapfile -t files < <(awk -F, -v mode="$mode" '$1 == mode && $2 ~ /[.]test$/ { print $2 }' tests/reports/black-box/26/executions.csv)
    MODE="$mode" tests/run-test --jobs 2 --keep-going "${files[@]}"
done
while read -r file; do
    python3 "$file" || exit 1
done < <(awk -F, '$1 == "release" && $2 ~ /[.]py$/ { print $2 }' tests/reports/black-box/26/executions.csv)
python3 _scripts/conformance-matrix.py
```

The [assessment guide](../../conformance/README.md) explains how the dashboard combines these results with previous records. The eight verified rows have current release evidence for their stated conditions. A pass cannot resolve missing normative text or establish compliance for an entire protocol.
