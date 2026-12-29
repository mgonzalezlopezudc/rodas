# Cooperative emergency braking review

**All 47 crossing runs passed in both extended release and debug builds.**
The [comparison](comparison.csv) and [replay data](../../../../showcases/automotive/emergency/data.js)
were byte-identical across modes. In the 10 ms crossing the cooperative
car stopped with 5.639 m of sampled clearance. Local sensing alone left
only 0.28 s until unbraked contact and the footprints overlapped. The
[study](../../../../examples/automotive/emergency/README.md) explains why
some commands missed the 2 ms budget without changing the sampled stop.

## Independent source review

On 29 December 2026 a fresh reviewer examined the working snapshot based
on `0926436c`. The [checker](../../../../examples/automotive/emergency/check.py),
scenario files, [capture helpers](../../../../examples/automotive/acf/check.py)
and model references were available to the reviewer. The reviewer derived
observables and failure conditions before comparing the three regression
claims, without consulting production code or run outputs. The
[review register](../../../quality/reviews.csv) records the context and
fingerprint. The [input hashes](inputs.sha256) identify the local inputs.

| Question | Observation required by the checker | Limit |
| --- | --- | --- |
| Does the car stop? | Complete native position grids, front position integrated from speed, a 10 ms speed ramp and sampled margins for the deterministic controls | No continuous collision detection or impact model |
| What caused the command? | Roadside walker measured at 3.1 s while the car reports no visibility, acceptance at risk, reconstructed snapshot and tag on both CAN buses and in both Ethernet captures | Unsigned radio observations, one latched command, Ethernet FCS excluded |
| What delayed or prevented it? | Queue service ordering by latency, fragment lengths, packet counts, gateway residence, wake timing, verification decision or abort and brake onset | Lengths alone cannot identify the interrupted frame. No later job demonstrates recovery after restart. |

The checker distinguishes one submission from two in the fixed segment
experiment. A lost second segment after submission could also explain
its absence from accepted tracks in `Delayed`. The paired sensor trials
record each seed's outcome without requiring a particular difference
between conditions. The [engineering plan](../../../../plan/pending/cooperative-emergency-braking.md)
identifies the ETSI TS 103 324 V2.1.1, IEEE 1722-2025, ISO 11898-1:2024
and AUTOSAR R24-11 model references. These checks cover selected model
behaviors and do not establish standards conformance.

## Execution

The local runs used OMNeT++ 6.5.0, extended INET tree
`a89dc9f21ee31a6dc6c08a23764506a74545fb8c`, SUMO 1.25.0 and
PyCryptodomeX 3.24.2. The launcher selected `libRODAS_ext.so` and
`libRODAS_ext_dbg.so`. Each run started at zero without warm-up and
reached the 8 s time limit. SUMO used seed 42. The CSV lists OMNeT++
seed sets. The checker converts femtosecond timestamps to integer
picoseconds by truncation. The preempting configuration replaces the
ordinary queue with two MAC queues. OMNeT++ reports the inherited
ordinary queue capacity as unused in that case.

The final checker processed saved output from both builds. After a
batch interruption, incomplete debug runs were rerun in fresh directories.
The eight existing integrated vehicle controls also passed in release.
Four edits to individual copies of release output failed as expected.
Changing the accepted measurement time from 3.1 to 3.0 s broke the
roadside match. Flipping one bit in the target capture broke the tagged
frame comparison. Moving the car 0.9 m at 4.22 s in `Late` broke speed
integration. Removing the verifier abort left `Interrupted` without its
required event.

From the repository root with the extended environment active, run

```bash
sha256sum -c tests/reports/black-box/16/inputs.sha256
for mode in release debug; do
    make -j4 MODE="$mode"
    python3 examples/automotive/emergency/check.py --mode "$mode" --jobs 3
done
python3 examples/automotive/vehicle/check.py --mode release
```

Open the [offline replay](../../../../showcases/automotive/emergency/index.html)
with the accompanying files in the same directory. Local Chromium checks
covered all 19 selections, event navigation and displayed minima. The
illustrated packet path interpolates between recorded milestones.
