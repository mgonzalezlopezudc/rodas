# Review 63 · SOME/IP-TP response limits and UDP delivery

**The receiver now accepts final segments carrying up to 1,396 data bytes.**
The old guard dropped valid responses with 1,393–1,396 bytes in the last
piece. The [limit fixture](../../../unit/SomeIpTpReceiveLimits_1.test)
first failed in release at 2,785 bytes, with a 1,392-byte prefix and
1,393-byte tail. After the correction, all [32 invocations](executions.csv)
passed on extended INET in release and debug.

## Why the last four bytes fit

[AUTOSAR FO R22-11, document 696](../../../../doc/project/evidence/standard/autosar/someip-r22-11/sources.csv)
limits the UDP SOME/IP payload to 1,400 bytes on p. 26. In §4.2.1.4
(pp. 51–53), PRS_SOMEIP_00723 and 00728 place a four-byte transport
word after the base header and account for it in Length. RODAS counts
that word against the payload budget. This leaves 1,396 data bytes.
00729 requires alignment when another piece follows, so the largest
continuing span is 16 × 87 = 1,392 bytes. The aligned maximum in 00730
and the example on p. 53 do not impose alignment on a final span.

The [receiver](../../../../src/rodas/applications/someip/SomeIpTransport.cc)
still checks every continuing span for alignment. The sender still partitions
at 1,392 by default. A peer can therefore send a legal two-piece message
that this sender would divide into three. The fixture injects independent
wire bytes in both directions, requires exact reconstruction for tails of
1,391–1,396 bytes and checks non-delivery at 1,397. It also checks
47–49 bytes at capacity 48 and 65,527–65,529 bytes at the local ceiling
of 65,528. That ceiling is a model choice.

## What reached the receivers

The [UDP harness](../../../module/SomeIpTpUdp.test) sends explicitly
segmented responses of 1,391–1,393, 1,399–1,401 and 2,783–2,785 bytes.
The sink checks all 17 datagrams in arrival order and every returned
original. Five further triples begin with a tail. A prefix with one
different field must leave the response pending, then the correct prefix
must complete it exactly. The five fields are service, method, protocol
version, interface version and base type. A TP request keeps the same
success code as the response, so a forbidden error-code combination
cannot explain the type result. Version rejection can occur during decoding.

The [wheel checker](../../../misc/someip/check_boundaries.py) uses the
production publisher and two subscribers. Three protected notifications
per client traverse the switch by 50 ms. The server capture must match nine
fixed datagrams per destination. The optional [traceTpHandoff](../../../../src/rodas/applications/someip/WheelSpeed.ned)
setting logs the complete restored message before application validation.
It defaults to false. The checker compares all 3,028 bytes per handoff
and separately checks accepted sample IDs.

| Payload capacity per client | Server datagrams | Handoffs per client | Accepted IDs per client |
| ---: | ---: | ---: | --- |
| 3,011 | 18 | 0 | None |
| 3,012 | 18 | 3 | 1, 2, 3 |
| 3,013 | 18 | 3 | 1, 2, 3 |

The capture cannot locate a drop at the smaller capacity. A server packet
alone does not prove arrival at the client. The fixed Profile 04 vectors
also leave independent CRC validation outside this check.

## Assessment decisions

Six [transport rows](../../conformance/someip.csv) move to verified within
their recorded limits. Header placement (00723), position (00725) and
Length (00728) use all serialized response pieces through a 65,528-byte
original. Transmission without duplication or overlap (00736) covers both
unicast destinations. Matching (00738) covers the five UDP probes. Restoring
the base type (00746) includes responses and protected notifications.
These rows share observations. The register now has 12 verified transport
rows, 23 partial and one optional.

**Survey remains the achieved level.** The harness selects segmentation
explicitly. It cannot establish a production decision between direct UDP
and TP for variable-size RPCs. The wheel subscriber still needs a reordered
protected transfer at the application boundary. The [Core audit](../../conformance/someip-core.md)
also identifies separate sender identity and session replacement checks.

## Reproduction

The [dependencies](dependencies.csv) and [fixture hashes](executions.csv)
identify the working tree inputs based on `2d6d7457`. The three new files
have separate [black-box reviews](../../../quality/reviews.csv). Select the
recorded extended INET tree before running these commands in Bash.

```bash
set -e
mkdir -p out
export TMPDIR="$PWD/out"
source setenv
for mode in release debug; do
    make -j4 MODE="$mode"
    OMNETPP_NED_PACKAGE_EXCLUSIONS="inet.examples;inet.showcases;inet.tutorials" \
        MODE="$mode" tests/run-test --jobs 4 --keep-going tests/unit/SomeIp*.test \
        tests/module/SomeIpTpUdp.test tests/protocol/someip/*.test
    for script in check_boundaries check_tp check_policy; do
        python3 "tests/misc/someip/$script.py" --mode "$mode"
    done
done
python3 _scripts/conformance-matrix.py --archive ../rodas-standards \
    --inet-tree "$(git -C "$INET_ROOT" write-tree)"
```
