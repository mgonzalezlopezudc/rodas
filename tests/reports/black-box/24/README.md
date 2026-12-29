# SOME/IP-TP sessions and receiver limits

**The wheel-speed publisher now wraps its active Session ID from 65535 to 1.** With a 1 ms sample period, the release capture contained 196,614 event datagrams for 65,538 complete notifications. Every group had three segments with the same session and the expected header intervals. The last five sessions were 65534, 65535, 1, 2 and 3. The [capture excerpt](rollover.csv) numbers events by transmission order. The independent [application vectors](samples.tsv) show that the sample counter continued increasing past 65535.

The publisher previously truncated the 32-bit sample number to 16 bits, which would produce zero at sample 65536. The [publisher](../../../../src/rodas/applications/someip/WheelSpeed.cc) now allocates a separate nonzero session before applying end-to-end protection. The [segmenter](../../../../src/rodas/applications/someip/SomeIpTransport.cc) rejects a zero session. Callers remain responsible for assigning the original session, including preserving request identity in responses.

## What changed at the receiver?

The receiver limits the assembled payload, including any protection header. For the telemetry profile, two full segments carry 1392 bytes each and the last carries 228. The message needs 3012 bytes even though no individual segment comes close to that size.

| Run through 50 ms | Receiver limit | Server event datagrams | Accepted samples |
| --- | ---: | ---: | ---: |
| Events | 3011 | 3 plain | 3 |
| Telemetry | 3012 | 9 segmented | 3 |
| Telemetry | 3011 | 9 segmented | 0 |

The [wire checker](../../../misc/someip/check_tp.py) compares the whole filtered sequence, including Session IDs, types, lengths, offsets, reserved bits and More Segments flags, and reads the client count independently. These results matched in extended debug and release. The capture checks header intervals. It cannot identify the contents of every segment or where a rejected message was discarded. The two profiles also change payload size, so this comparison leaves oversized traffic with segmentation disabled untested.

The [receiver fixture](../../../unit/SomeIpReassembly_1.test) distinguishes those boundaries directly. With one available peer slot, a second address cannot deliver at time arguments 0 and 99 but succeeds at 100. Two configured event IDs finish in opposite arrival orders using the same address, port, client and session. Each assembler receives a foreign ID as a control. This exercises the two buffers directly, without socket dispatch.

The default receiver overwrites previous bytes on overlap. Setting `tpCancelOnConflict = true` cancels a message when overlapping data differ. Matching retransmissions still permit completion. A cancelled or oversized session stays closed until replacement or expiry. The [WheelSpeed parameters](../../../../src/rodas/applications/someip/WheelSpeed.ned) default to 65528 payload bytes and cancellation disabled. The assembler defaults to 32 peer slots per configured message ID. These limits and the 100 ms lifetime are model choices. AUTOSAR FO R22-11 recommends respecting the buffer limit in PRS_SOMEIP_00743 and permits configurable cancellation in 00753.

## Verification scope

On 29 December 2026 the [input snapshot](inputs.sha256) was based on `6a308f8d`. Separate black-box reviewers examined the two new files and their nine [claims](../../../quality/claims.csv). The [review register](../../../quality/reviews.csv) records their observations and limits. The three SOME/IP unit fixtures and two SOME/IP protocol fixtures passed in extended release and debug, including reruns of the final receiver fixture. The Python suite passed 106 tests. The earlier full native run in [review 23](../23/README.md) predates these changes.

For negative controls, an isolated C++ driver ran the receiver fixture's activity with assertions disabled and an exception adapter. The unchanged activity passed. Removing zero-session rejection, disabling conflict cancellation, bypassing the payload cap and bypassing Method ID matching each failed the corresponding check. Separately, a replay of the UDP capture records with the expected scalar passed. Inserting a duplicate, shifting the second offset, changing one session, reversing two segments or reducing the scalar each failed the wire checker.

See the [Scapy comparison](../../conformance/someip-peer.md) for independent packet construction and the fragmentation discrepancy. The [36 assessment rows](../../conformance/someip.csv) now all have evidence links. The six previously empty rows include both mandatory behavior and an optional policy. A link records an observation within its stated scope.

## Reproduction

Use the [extended environment](../../../../README.md#extended-framework) with OMNeT++ 6.5.0 and INET base `413f502e0db5`. From the repository root run

```bash
source setenv
for mode in release debug; do
    make MODE="$mode" -j4 || exit 1
    MODE="$mode" tests/run-test tests/unit/SomeIp*.test tests/protocol/someip/*.test || exit 1
    python3 tests/misc/someip/check_tp.py --mode "$mode" || exit 1
done
```

The long run is separate from the automated 50 ms checks. Use an empty results directory with about 250 MB available.

```bash
root=$PWD
mkdir -p "$root/out/tp/wrap"
(
    cd examples/automotive/someip || exit 1
    "$root/bin/rodas" --release -u Cmdenv -f events.ini -c Telemetry -r 0 \
        --sim-time-limit=65.563s --result-dir="$root/out/tp/wrap" \
        '--*.server.app[0].samplePeriod=1ms' '--**.checksumMode="computed"' \
        '--**.fcsMode="computed"' '--*.server.numPcapRecorders=1' \
        '--*.server.pcapRecorder[0].fileFormat="pcap"' \
        "--*.server.pcapRecorder[0].pcapFile=\"$root/out/tp/wrap.pcap\""
)
python3 - <<'PY'
from pathlib import Path
import runpy
events = runpy.run_path("tests/misc/someip/check_tp.py")["events"]
observed = list(events(Path("out/tp/wrap.pcap")))
expected = [(n % 65535 + 1, 0x22, header, size) for n in range(65538)
            for header, size in [(1, 1392), (1393, 1392), (2784, 228)]]
if observed != expected:
    raise ValueError("Unexpected session, type, TP header, length or count")
print(len(observed), "datagrams matched")
PY
```

The server created sample 65539 at the simulation limit of 65.563 s. Its transmission did not finish in the observation window. The client accepted 65538 samples. In the excerpt, vector 98 records sample creation and vector 47 records acceptance.
