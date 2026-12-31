# Review 56 · GeoNetworking expiry and facilities interchange

A [three-station fixture](../../../protocol/itsg5/GeoNetworkingExpiry.test)
uses a shortened location lifetime of 10 ms and disables beaconing.
The middle station receives identified payloads from the first, last
and first stations. For both deliveries from the first station, the
location and neighbor queries succeed one picosecond before expiry and
fail at equality. They also distinguish the other peer alone, both peers
and the first alone. Both [builds passed](../45/executions.csv).

The clock starts at the observed endpoint delivery. The test cannot
establish physical deletion of a table entry. A lookup filter could
produce the same result. The other peer's exact deadline remains
unobserved. F228 is partial against [ETSI TS 103 836-4-1 V2.2.1 §8.2.3](../../../../doc/project/evidence/standard/etsi/ts-103836-4-1-v2.2.1/requirements.csv).
Exercise actual removal and a refresh across the earlier deadline with
the specified 20 s lifetime next.

The [Vanetza exchange](exchange.csv) reproduced the prior binary hashes.
The peer accepted the 47, 70 and 114 byte packets carrying BTP-A, CAM and
DENM respectively. The separate facilities check decoded CAM, DENM and
CPM inputs of 26, 54 and 65 bytes and rejected two controls per message.
Reuse the [peer procedure](../42/README.md#reproduction) with
`d="$PWD/out/r45"`. The locally reused binary still lacks an independently
reconstructed build history. The peer observations leave the [wireless
interpretation questions](../../conformance/questions-28.md) open.
