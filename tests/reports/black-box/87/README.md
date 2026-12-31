# Review 87 · Late frames in vector recovery

With a two-position shared history, a previously unseen update reached the
client link when it was one position behind the reference. At two positions
behind, the same update was discarded. Increasing the history to three
restored delivery. The [fixture](../../../misc/automotive/check_vector_reordering.py)
uses the zonal Replication scenario with the extended INET vector merger.

## A gap followed by a late copy

The primary link goes down at 30 ms and comes back at 40 ms, removing
only sequence 1. The secondary link still carries that update. Its
delay determines whether it reaches the bridge before or after primary
sequence 3. Through 60 ms the primary capture must show 0, 2, 3 at 25,
45 and 55 ms. All times allow less than 1 ms for forwarding and capture.
The test checks each R-tag, VLAN, payload and arrival window on both paths
and the exact untagged wheel payload sequence at the client link.

| Delay | History | Recovery | Secondary input | Client link | Duplicates | Rogues | Out of order |
| --- | ---: | --- | --- | --- | ---: | ---: | ---: |
| 12 ms | 2 | Shared | 0, 1, 2 | 0, 2, 1, 3 | 2 | 0 | 2 |
| 22 ms | 2 | Shared | 0, 1 | 0, 2, 3 | 0 | 2 | 1 |
| 22 ms | 3 | Shared | 0, 1 | 0, 2, 3, 1 | 1 | 0 | 2 |
| 22 ms | 2 | Individual | 0, 1 | 0, 2, 0, 3, 1 | 0 | 0 | 1 |

Under [IEEE 802.1CBdb-2021](../../../../doc/project/evidence/standard/ieee/802.1cbdb-2021/sources.csv)
§7.4.3.4, a signed difference lies inside the window when
−H < delta ≤ H. The redline removes the equals sign from the positive
rejection comparison on printed page 22. This lets primary 2 advance the
reference from 0 even at H = 2. That jump contributes one out-of-order
event. An accepted late update contributes another. At 22 ms delay,
secondary 0 and 1 are both two positions behind their respective references.
At H = 3 only the previously unseen 1 passes.

In the Individual case each member stream has its own recovery instance
([IEEE 802.1CB-2017](../../../../doc/project/evidence/standard/ieee/802.1cb-2017/sources.csv)
§7.5). Both copies of 0 reach the observed link. There is no subsequent
shared elimination stage in this configuration. The 100 ms timeout exceeds
the run duration. The scalar counts include one initialization reset per
instance and cannot attribute a discard to a particular packet. Repeated
late arrivals within one member history, wraparound and timer reload on
Individual discards remain open. [Review 83](../83/README.md) covers the
forward window and shared timeout.

## Reproduction

All four cases passed in release and debug with extended INET. Run the
[commands](executions.csv) from the project root using the [recorded inputs](dependencies.csv).
