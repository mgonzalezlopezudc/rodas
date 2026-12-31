# Review 76 · PLCA participant resynchronization

The [edge example](../../../../examples/automotive/edge/omnetpp.ini) selects
[ResyncPlca](../../../../src/rodas/physicallayer/wired/ethernet/ResyncPlca.cc)
for its participants. The coordinator and the INET checkout are unchanged.
The [new fixture](../../../module/PlcaResync.test) checks both failures
from [Review 72](../72/README.md) and two controls in release and debug.

## Experiment

One participant has ID 1 and one queued 8-byte application payload.
The probe supplies the short carrier pulse directly to the PLCA service
and sends BEACON and COMMIT signals through a 1 m link. The actual receive
command times include 5 ns propagation. The probe checks synchronization
and opportunity signals and all PHY transmission starts through 1100 µs.

| Run | Stimulus | Required control outcome | Only permitted PHY starts |
| --- | --- | --- | --- |
| 0 | Carrier from 10 to 11 µs, BEACON at 30.005 µs | RESYNC between 14.6 and 15.4 µs | COMMIT then DATA at 38.405 µs |
| 1 | Same pulse, BEACON at 12.005 µs | No RESYNC after initialization | COMMIT then DATA at 20.405 µs |
| 2 | BEACONs at 10.005 and 1000.005 µs, peer COMMIT at 900.005 µs | Exactly IDs 0–255 before the second beacon, RESYNC at 828.005 µs | COMMIT then DATA at 1005.205 µs |
| 3 | Same pulse as run 0, BEACON at 15 µs | No RESYNC after initialization | COMMIT then DATA at 23.4 µs |

[IEEE 802.3cg-2019](../../../../doc/project/evidence/standard/ieee/802.3cg-2019/sources.csv)
§148.4.4.4 specifies 4 µs with a tolerance of ±0.4 µs. Figures 148–3
and 148–4 connect timeout and opportunity 255 to RESYNC. Runs 0, 1
and 3 use 64-bit opportunities at 10 Mb/s, so ID 1 begins 6.4 µs after
the 2 µs beacon ends. Run 2 uses 32-bit opportunities. Its first ID 0
starts at 12.005 µs, placing ID 255 exactly 255 × 3.2 µs later.
A peer COMMIT during the subsequent wait must not advance the old counter.

In a release control run with only the participant type selection removed
from the generated configuration, INET started transmission at 17.4 µs
in run 0 and reported an out-of-range ID at 831.205 µs in run 2. Runs
1 and 3 completed. These comparisons are separate from the passing
[execution ledger](executions.csv).

## Boundaries and reproduction

The wrapper cancels INET's new wait at ID 255 before simulation time
advances. A transient WAIT_TO can be visible at that same timestamp.
The deadline control observes the outcome at the nominal interval.
It cannot distinguish a later expiration within tolerance from a command
processed first at a tie. With shorter opportunities, transmission can
begin before validation expires. INET's inability to abort a frame already
in progress remains a limitation. The scenarios exclude configured local
ID 255, duplicate IDs, collisions and physical signal qualification.

Use the [recorded inputs](dependencies.csv) and commands in the ledger.
Build both modes with the extended INET tree, then source `setenv` and
run from the checkout root. The release and debug probes each reported
all four scenario numbers. The edge comparison delivered all 30 frames
in each configuration in each build. The separate release outage check
covered both the 8 ms and 18 ms link restoration times.
