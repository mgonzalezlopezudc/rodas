# Review 33 · Concurrent SOME/IP-TP receivers

Four requests with the same Message ID and Session ID completed independently.
Compared with the first client, each other client changed only one key field,
the sender IP address, port or Client ID. The [fixture](../../../unit/SomeIpTpIsolation_1.test)
interleaves their prefixes, middle pieces and suffixes in three different orders.
Every completion must have the expected header and all 33 data bytes for that
client. [PRS_SOMEIP_00740](../../conformance/someip.csv) is verified for these
four decoded requests with a four-context limit.

The three positions use different reserved bits. Across eight runs of the
loop, every value occurs at each position. This catches a receiver that
incorrectly requires equality between adjacent pieces. Eight triples leave
other combinations open under 00726.

| Probe | Required observable outcome |
| --- | --- |
| Missing middle at offset 16 | Supplying the middle late and repeating the final piece cannot complete the old request. |
| Empty final data, offset 0xfffffff0 or 15-byte nonfinal piece | Each prevents completion with the prior prefix. The specific discard policy is a regression. |
| Parallel port and new session | The other port completes in descending order. A fresh request completes at the 48-byte limit. |
| Duplicate suffix before prefix | Vary its first or last byte. The later value wins by default. With cancellation enabled there is no completed frame, including on replay. |

The observations cover the reassembly interface at one timestamp. An absent
frame cannot distinguish deleting state from suppressing delivery. Socket
routing, expiry during reception, descending gaps and conflicting partial
overlaps remain follow-ups. The configurable cancellation branch in 00753
remains optional. [AUTOSAR FO R22-11](../../../../doc/project/evidence/standard/autosar/someip-r22-11/requirements.csv)
§4.2.1.4 supplies the applicable receiver requirements.

The explicit exceptions and completion marker passed in both builds.
See [commands and outcomes](executions.csv), [dependencies](dependencies.csv),
[input hashes](inputs.sha256) and [reproduction](../34/README.md).
