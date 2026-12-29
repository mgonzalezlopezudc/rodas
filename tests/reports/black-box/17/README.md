# Signalized junction review

**All 55 runs passed in both extended debug and release.** The CSV and
replay data matched byte for byte across builds. The car braked twice in `Repeat` and
passed both walkers with a minimum sampled clearance of 3.072 m.
In `FirstOnly` the car stopped for the first walker but overlapped
the second. The [study](../../../../examples/automotive/intersection/README.md)
explains the [comparison table](comparison.csv) and uses the
[interactive replay](../../../../showcases/automotive/intersection/index.html)
to distinguish an interrupted command from a withdrawn one.

The extended release regression runs also passed all 46 earlier perception
cases and 19 sidelink comparisons. The 47-run emergency braking study
reproduced its [published CSV](../16/comparison.csv) and
[replay data](../../../../showcases/automotive/emergency/data.js) byte for
byte. All 106 Python tests passed.

## Independent source review

On 29 December 2026 a fresh reviewer examined the working snapshot based
on `bbfddc6f`. The reviewer used the
[checker](../../../../examples/automotive/intersection/check.py), its
network and scenario inputs, [capture helpers](../../../../examples/automotive/acf/check.py),
[scene](../../../../examples/automotive/intersection/scene.md),
[credential policy](../../../../examples/automotive/intersection/trust.md)
and [experiment design](../../../../plan/pending/resilient-urban-intersection.md).
The reviewer derived the failure conditions before consulting the four
claims, without reading implementation code or execution results.
The [review register](../../../quality/reviews.csv) records the final
fingerprint. The claims distinguish observed queue overload from a
capacity measurement and record resource outcomes separately from
application acceptances.

| Question | Required evidence | What could still pass |
| --- | --- | --- |
| Can the controller intervene twice? | Two decision sequences, timed onsets and withdrawals, sampled stops with motion between them, per-walker clearance and the single-command control | Errors between the 20 ms samples, or a small timing change to the single-command release |
| Can a later command survive an interruption? | An abort at 3.041 s, no acceptance of serial 1 and acceptance of serial 2 between 3.243 and 3.244 s | The abort vector does not carry a serial number. Recovery after a longer outage remains untested. |
| Are the signed inputs distinguishable? | Independent Ed25519 verification of logged sender envelopes, rejection controls and positive queue-drop counts in the slow dual-sender case | The expired certificate is already invalid at submission. The checker cannot locate the exact validity check within the service interval. |
| Are the comparisons paired? | Matching sensor logs and CPM bytes within each seed and route, and 149 matching periodic roadside payloads and generation timestamps across radio paths | The paired comparisons impose no improvement threshold. Aggregate counts cannot prove a per-slot identity mapping. |

These are model regression claims. The CPM codec uses the planar
ETSI TS 103 324 V2.1.1 subset. The experimental signature envelope is
separate from ETSI TS 103 097. The resource pool is a deterministic
sidelink model without a calibrated NR physical layer.

## Inspect the second encounter

Open the [source CAN capture](repeat/can.pcap), [talker Ethernet capture](repeat/sent.pcap),
[listener Ethernet capture](repeat/received.pcap) or [destination CAN capture](repeat/target.pcap)
in Wireshark. Both CAN captures contain 34 frames. The Ethernet captures
each contain 35 frames, including one outside the `0x22f0` stream. On
the destination bus the first cancellation appears in frame 17, the
second brake request in frame 18 at 6.620311 s and the final cancellation
in frame 34. Filter on `can.id == 0x100` or `eth.type == 0x22f0` as
appropriate. The CAN payload begins with the serial number. The checker
compares frame bytes in capture order and uses the simulation vectors
for admission and acceptance timing.

The [Qtenv recording](../../../../showcases/automotive/intersection/qtenv.mp4)
contains six edited excerpts. Its four capture files matched these
release captures byte for byte. The displayed clock shows brake onsets at
3.24041723 s and 6.82039187 s. Qtenv recorded counts without vector
samples, so the interactive page uses the Cmdenv output. Browser checks
covered all 17 selectable scenarios, closest-approach jumps, playback,
signal changes, event filters, video seeking and the mobile layout.
Pending intervals are inferred from accepted requests and withdrawals.

## Reproduction and negative controls

The local build used OMNeT++ 6.5.0, extended INET tree
`a89dc9f21ee31a6dc6c08a23764506a74545fb8c`, SUMO 1.25.0, libsodium
and PyCryptodomeX 3.24.2. The release and debug libraries are
`libRODAS_ext.so` and `libRODAS_ext_dbg.so`. Runs use no warm-up,
a 16 s limit, SUMO seed 42 and the OMNeT++ seed sets listed in the
CSV. The checker validates run identities against the log, scalar and
vector files and truncates event times to integer picoseconds. Each
case uses a fresh directory. The final checker can evaluate saved
runs with the same case and seed layout.

From the repository root with the extended environment active, verify
the [inputs](inputs.sha256) and run

```bash
sha256sum -c tests/reports/black-box/17/inputs.sha256
for mode in release debug; do
    make -j4 MODE="$mode"
    python3 examples/automotive/intersection/check.py --mode "$mode" --jobs 3
done
```

Five separate edits to copies of release output failed on replay.
Removing the second brake onset in `Repeat`, the abort event in `Restart`
or the last slot outcome in `Mode2` broke the corresponding event check.
Changing the last hexadecimal digit of a logged `Signed` envelope
failed signature verification. Flipping a bit in the destination
CAN capture for `Sensor` seed 1 broke the frame comparison.
