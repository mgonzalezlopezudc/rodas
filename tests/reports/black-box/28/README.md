# End-station and receiver evidence

**The two simulated Ethernet end stations have complementary capabilities. Neither satisfies all mandatory requirements of the declared IEEE 802.1DG profile.** The [item register](../../conformance/pcs-28.csv) gives each endpoint a separate answer for all 58 Annex A items. The client has eight traffic classes but lacks the selected receive functions. The server exercises 64 receive paths but has only one egress queue.

The [assessment](../../conformance/README.md) covers 225 conditions across all protocols. Five new rows cover CAN coordinator indications and four facilities decoders. The end-station declaration and a restricted PC5 pool configuration moved from missing to partial. Directed J1939 abort handling moved from missing to unresolved because Linux provides a comparison while the SAE requirements remain unavailable. Nine conditions remain verified. The six remaining missing capabilities concern three physical-layer profiles, J1939 FD, the PC5 air-interface SCI decoder and negotiated service establishment. All [seven open questions](../../conformance/questions-28.md) remain unresolved for the cited editions.

## What the simulations show

| Area | Observation | Boundary |
| --- | --- | --- |
| [TSN](../../conformance/pcs-28.md) and [PLCA](../../conformance/wired-28.md) | Three simultaneous bursts left in order 7, 6, 0 at first contention. Swapping two destinations shifted the first handoff by 80 ns. A long beacon gap caused status loss and recovery at three stations. | Selected departure and credit samples, a configured watchdog and simulated links. |
| [gPTP](../../conformance/clock-28.md) | Ethernet Announce traffic drove primary selection, timeout, backup selection and recovery. Reversed priority and a different domain changed the outcome. | Fixed lifetime, no Path Trace TLV, incomplete master selection and no physical clock accuracy measurement. |
| [PC5](../../conformance/pc5-28.md) | Two UPER inputs yielded 11 and 22 candidate tokens. The selected SCI bytes matched the native 5G-LENA simulator headers. | Restricted pool adapter, static service IDs and simulator header encoding. The MCS must now be in 0–28 even with both optional profiles disabled. |
| [CAN and J1939](../../conformance/wired-28.md#why-can-data-follow-an-abort) | Three data frames appeared between the captured receiver abort and the buffered sender's failure report. Two clocks supplied offset transmit and receive timestamps. | Opt-in Classical aborts, application buffering and modeled sampling points. |
| [AUTOSAR](../../conformance/autosar-28.md) | Both configured peers had to indicate readiness. A receiver checkpoint preserved the verified counter across process restarts. | One bus, one file writer, no authenticated synchronization protocol or crash guarantee. |
| [ITS](../../conformance/facilities-28.md) | Independent CAM, DENM, CPM and IVIM payloads round-tripped. Each one-byte truncation failed. Credential replacement changed the accepted IVIM sequence. | Four selected inputs and a synthetic credential envelope. The final repeated update also fell outside the credential lifetime. |

Seven independent [file reviews](../../../quality/reviews.csv) cover 18 new [regression claims](../../../quality/claims.csv). They establish what the assertions discriminate. They do not promote any additional condition to verified.

## Execution record

Each of the 223 native fixtures passed in [release](native-release.jsonl) and [debug](native-debug.jsonl), with no skips. The [execution inventory](executions.csv) also includes 17 release checkers and one additional debug execution of the PC5 checker, counting each checker once per mode regardless of how many scenarios it runs. The additional Vanetza run repeats a native fixture and counts once. The 106 Python unit tests, native 5G-LENA query and sensitivity checks are outside these totals.

The native suites used six workers per mode. The Announce sender's range and timer guards and the optional cellular adapter's retry field changed after the native builds. No native fixture uses those components. The focused release checkers ran against the rebuilt libraries. The [workflow](../../../../.github/workflows/verification.yml) includes all six new release checkers and discovers the native fixture with the rest of the suite. These results are local.

## Reproduction

The local working tree was based on `4e12817e063f398c8fe88817cf53ab09539fc730`, with OMNeT++ 6.5.0 and extended INET tree `39544ff9c850f9cfde76c44488a152466a370540`. Use the [input manifest](inputs.sha256) for this snapshot. The [dependency groups](dependencies.csv) map selected inputs to each archived result. They omit external binaries and toolchains. The dashboard compares each review against its own input records, so later code changes can flag earlier runs without changing their original results.

Load the extended INET, RODAS, SUMO and Simu5G environments and build both modes. The application checks use OpenSSL, PyCryptodomex 3.24.2, Pycrate 0.8.1 and asn1tools 0.169.0. Run the following in Bash from the repository root.

```bash
set -e
review=tests/reports/black-box/28
sha256sum --quiet -c "$review/inputs.sha256"
mapfile -t files < <(awk -F, '$1 == "release" && $2 ~ /[.]test$/ {print $2}' "$review/executions.csv")
for mode in release debug; do
    MODE="$mode" OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials' \
        tests/run-extended --wired-ned --reuse-probe-rules --reuse-launcher --jobs 6 --batch-generate --keep-going "${files[@]}"
done
unset OMNETPP_NED_PACKAGE_EXCLUSIONS
python3 tests/misc/cellular/check_pc5_28.py --mode debug
while read -r file; do
    python3 "$file"
done < <(awk -F, '$1 == "release" && $2 ~ /[.]py$/ && $2 !~ /check_facilities_peer[.]py/ {print $2}' "$review/executions.csv")
python3 _scripts/conformance-matrix.py --inet-tree "$(git -C "$INET_ROOT" write-tree)"
```

For the remaining checker, follow the [Vanetza exchange](../../../protocol/itsg5/vanetza-interoperability.md) in release mode and [independent payload comparison](../../conformance/facilities-27.md). The external repeat used the existing Vanetza peer executable with SHA-256 `c9de0a4e506f9076a81ffc7be07d9878cfc391de2de503b812d13ace70f3834f`. Fresh peer bytes matched the stored inputs, Vanetza verified the returning BTP-A, CAM and DENM, and the independent encoders matched the 26-byte CAM, 54-byte DENM and 65-byte CPM. Each comparison rejected both changed-field controls. The [PC5 reference commands](../../conformance/pc5-28.md) regenerate the simulator SCI and ASN.1 pool examples.

## Sensitivity checks

After successful runs, separate in-memory changes to observations substituted timeout for resource refusal, delayed the first class 6 departure by 1 ns, removed the first station's recovery sample and flipped the last bit of second-stage SCI. The respective checkers rejected all four changes. The dashboard importer accepted a complete synthetic job and rejected a missing fixture, a duplicate, a failing exit and a stale digest. A different INET tree invalidated release evidence. These controls are outside the execution totals.
