# Review 92 · Individual recovery timeout and sequence wraparound

Individual vector recovery discarded repeated numbered frames across the
original timeout. Both duplicate and rogue discards postponed the reset.
The next frame passed after arrivals stopped long enough for the timer to
expire. In a separate run, recovery accepted 0 immediately after 65535
and rejected late replays of numbers already delivered.

The [fixture](../../../module/TsnIndividualRecovery.test) supplies complete
numbered packets directly to extended INET's `VectorStreamMerger`. Each
packet has a distinct marker, so the receiving probe can identify which
arrival passed even when several packets carry the same sequence number.
It checks each forwarded marker and its time, aggregate discard counts,
and the reset signal through a run that includes a 32 ms observation
checkpoint. Each case configures one input stream and a two-position
history.

## Discards and timer reload

The first sequence number is 27 at 2 ms. The fixture then sends 27 in the
duplicate cases or 31 in the rogue cases at 8, 13, 19 and 30 ms. The 10 ms
timeout uses 1000 ticks per second. The 13 ms probe arrives after the
deadline set by the first acceptance at 2 ms. The 19 ms probe arrives
after the deadline the 8 ms discard would have set. In Individual
recovery both probes are discarded. The final discard at 19 ms moves the
deadline to 29 ms and the 30 ms arrival passes.

| Recovery | Repeated sequence | Forwarded at (ms) | Timer resets at (ms) | Duplicate total | Rogue total |
| --- | ---: | --- | --- | ---: | ---: |
| Individual | 27 | 2, 30 | 29 | 3 | 0 |
| Shared | 27 | 2, 13, 30 | 12, 23 | 2 | 0 |
| Individual | 31 | 2, 30 | 29 | 0 | 3 |
| Shared | 31 | 2, 13, 30 | 12, 23 | 1 | 1 |

In the shared rogue case, 31 is four positions ahead of 27 and outside
the history window at 8 ms. Once accepted at 13 ms after reset, 31 becomes
the reference, so the 19 ms frame is a duplicate. The reset count in
each run includes the initialization reset in addition to the timed resets
shown above.

[IEEE 802.1CBdb-2021](../../../../doc/project/evidence/standard/ieee/802.1cbdb-2021/sources.csv)
§7.4.3.4 reloads the Individual recovery timer on numbered duplicate and
rogue discards. [IEEE 802.1CB-2017](../../../../doc/project/evidence/standard/ieee/802.1cb-2017/sources.csv)
§§7.4.3.2.4 and 7.4.3.3 describe expiry and the reset that allows the next
frame to pass. The test exercises the model's schedule at one integral
timeout and one tick rate. All frames arrive away from timer expiry.

## Wraparound with active history

The separate Individual case uses a 100 ms timeout. The input sequence
is 65535, 0, 65535, 1, 65535, 2, 0 at 2 through 8 ms. The probe requires
exactly the frames at 2, 3, 5 and 7 ms, one duplicate, two rogues, zero
out-of-order count and only the initialization reset.

The signed modular difference from 65535 to 0 is +1. Once 0 advances
the reference, the first replay of 65535 is a seen frame at −1. After 1
advances the reference, the next replay of 65535 reaches the excluded
−2 boundary. The last replay of 0 also reaches −2 relative to 2. This
checks one consecutive transition across the 65,536-value sequence space
specified in IEEE 802.1CB-2017 §§7.4.3.2.1 and 7.4.3.2.3, using the
signed window in IEEE 802.1CBdb-2021 §7.4.3.4. Separate final discard totals
cannot assign a reason to a specific rejected packet. The fixture exercises
the merger's numbered input and output and leaves R-tag encoding, decoding
and bridge forwarding to the zonal fixtures in [Review 83](../83/README.md)
and [Review 87](../87/README.md).

## Reproduction

All five cases passed in release and debug with extended INET at
`413f502e0db5d3bb6f1e8c37e8776fc2a9fea551`. Select a matching extended
INET and RODAS build, then run from the project root.

```bash
export TMPDIR="$PWD/out"
source setenv
unset OMNETPP_NED_PACKAGE_EXCLUSIONS
MODE=release tests/run-test tests/module/TsnIndividualRecovery.test
MODE=debug tests/run-test tests/module/TsnIndividualRecovery.test
```

The [execution ledger](executions.csv) records both commands and the [input manifest](dependencies.csv) identifies the tested sources.
