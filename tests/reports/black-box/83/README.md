# Review 83 · Forward gaps and reset in vector recovery

With a two-position history, the first update after sequence 0 passed at
sequence 2 and failed at sequence 3. With the same arrivals on both paths,
shortening the timeout from 100 ms to 35 ms allowed sequence 4 through.
The [fixture](../../../misc/automotive/check_vector_recovery.py) explicitly
selects extended INET's `VectorStreamMerger` for the zonal `Replication`
scenario. The default configuration retains its existing merger.

| Links restored | Timeout | Each tagged input | Client payloads | Passed | Duplicate discards | Rogues | Resets |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| 40 ms | 100 ms | 0, 2, 3, 4 | 0, 2, 3, 4 | 4 | 4 | 0 | 1 |
| 50 ms | 100 ms | 0, 3, 4 | 0 | 1 | 1 | 4 | 1 |
| 50 ms | 35 ms | 0, 3, 4 | 0, 4 | 2 | 2 | 2 | 2 |

The fixture interrupts both paths at 30 ms. It checks sequence tags and
wheel payloads on VLANs 1 and 2, then identifies the untagged client
frames by payload. Each arrival must fall within a 1 ms window starting
at 25 ms plus 10 ms per sequence number. The last four columns give final
merger counters, including initialization as one reset. They cannot assign
a specific discard reason to each frame.

For IEEE 802.1CBdb-2021 §7.4.3.4, the last two runs bracket effective
expiry between arrivals 30 and 40 ms after sequence 0. The evidence
covers shared recovery on one stream. Exact expiry, older arrivals,
wraparound and Individual recovery remain open. See the
[amendment assessment](../../conformance/tsn-amendments.md).

Both modes passed all three scenarios. With the [recorded inputs](dependencies.csv)
and matching extended builds, repeat the [runs](executions.csv) from the project root.

```bash
source setenv
python3 tests/misc/automotive/check_vector_recovery.py --mode release
python3 tests/misc/automotive/check_vector_recovery.py --mode debug
```
