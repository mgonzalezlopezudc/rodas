# Review 101 · Ethernet reception and recovery across Compound Streams

Two Compound Streams delivered frames with the same Ethernet R-tag sequence
numbers independently. Within each Compound Stream, recovery suppressed
redundant copies that arrived on its other Member Stream. A corrupt Ethernet
frame was discarded at the FCS checker, and the valid copy of its sequence
number was still delivered.

[Review 96](../96/README.md) starts after the Ethernet R-tag protocol
identifier (TPID). This [fixture](../../../module/TsnEthernetStreamRecovery.test)
injects complete Ethernet MAC frames as bytes, from destination address through
frame check sequence (FCS). INET checks the FCS, decodes the MAC header and
dispatches based on the outer EtherType. For EtherType `0xF1C1`, the R-tag
checker extracts the 16-bit sequence and restores the inner EtherType. The
stream decoder then matches the destination address against four configured
Member Streams. Members `a1` and `a2` share vector recovery for Compound
Stream `a`, and `b1` and `b2` share a separate instance for Compound
Stream `b`.

| Arrival (ms) | Member | Sequence | Observed result |
| ---: | --- | --- | --- |
| 2 | a1 | `0x1234` | Delivered as `a` |
| 3 | b1 | `0x1234` | Delivered as `b` |
| 4 | a2 | `0x1234` | Duplicate |
| 5 | a2 | `0x1235` | Delivered as `a` |
| 6 | b2 | `0x1234` | Duplicate |
| 7 | — | — | Delivered on the plain IPv4 path |
| 8 | b2 | `0x1235` | Delivered as `b` |
| 9 | a1 | `0x1235` | Duplicate |
| 10 | b1 | `0x1235` | Duplicate |
| 11 | a1 | `0x1236` | Dropped at the FCS checker |
| 12 | a2 | `0x1236` | Delivered as `a` |

The probe supplies the ingress interface and the outer Ethernet protocol as
metadata. It checks the recovered addresses, member name, sequence number,
restored IPv4 indication and exact payload of each frame entering recovery.
The output checks require the corresponding packet identities and payloads,
compound names and sequence numbers at the listed times. The probe observes
each duplicate-counter increment and watches both output paths through
14 ms. The FCS octets were computed independently with Python's
`zlib.crc32`. The 11 ms frame has one flipped FCS bit, and the 7 ms control
uses outer EtherType `0x0800` and arrives without sequence or stream metadata.

R-tag layout and decode follow [IEEE 802.1CB-2017](../../../../doc/project/evidence/standard/ieee/802.1cb-2017/sources.csv)
§7.8 item c, Figure 7-4 and §7.8.1 Table 7-1. Sequence recovery across members
is described in §§7.4.2 and 7.4.3.4, as amended by
[IEEE 802.1CBdb-2021](../../../../doc/project/evidence/standard/ieee/802.1cbdb-2021/sources.csv)
§7.4.3.4. The FCS format and invalid-frame criterion are described in
[IEEE 802.3-2018](../../../../doc/project/evidence/standard/ieee/802.3-2018/sources.csv)
§§3.2.9 and 3.4. The plain-frame route and the point at which the bad frame
is discarded are checks of the configured model.

The scope is Ethernet MAC reception with a configured address map, zero
R-tag reserved bits, one inner EtherType, a two-position recovery history and
timer expiry disabled. The two streams' sequence assignments and the
construction of redundant copies are fixture inputs. The injection starts at
the FCS checker in the receive pipeline, after physical-layer reception. The
MAC checker runs in promiscuous mode so the probe can use four unicast
destinations on one ingress interface.

## Controls

Three release-mode controls each failed at the expected check:

- One recovery history for all four members produced three outputs and six
  duplicate events. The fixture required five outputs and four duplicates.
- A separate history for each member allowed the duplicate at 4 ms to reach
  the output.
- Restoring the flipped FCS bit allowed the 11 ms frame to reach recovery,
  where the ingress check rejected it as unexpected.

## Reproduction

The fixture passed one run each in release and debug with extended INET
based on `413f502e0db5d3bb6f1e8c37e8776fc2a9fea551`. Select a matching
extended INET and RODAS build, then run from the project root.

```bash
export TMPDIR="$PWD/out"
source setenv
unset OMNETPP_NED_PACKAGE_EXCLUSIONS
MODE=release tests/run-test tests/module/TsnEthernetStreamRecovery.test
MODE=debug tests/run-test tests/module/TsnEthernetStreamRecovery.test
```

The tested fixture's SHA-256 is
`f09fecf60b71a929a9c671e91dc1a0e047e8d1c0528c6c912c617e07656910d4`.

[Execution ledger](executions.csv) · [Input manifest](dependencies.csv)
