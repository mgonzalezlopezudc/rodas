# Review 57 · J1939 Classical transport and the FD boundary

The [Linux runs](linux.csv) repeated the stored transfer and diagnostic
comparisons using isolated virtual buses. Four additional live comparisons
used the existing [directed transfer helper](../../../../examples/automotive/j1939/check_peer29.py).
The ordered extended identifiers and eight-byte data fields matched in
each case. Linux and RODAS generated separate exchanges.

| Application bytes | Frames | Boundary |
| ---: | ---: | --- |
| 13, 14, 15 | 5, 5, 6 | A third seven-byte data field becomes necessary |
| 111, 112, 113 | 19, 19, 20 | Sixteen data packets give way to seventeen |
| 1,784 and 1,785 | 258 each | The last data packet is partial or full |

A separate attempt to initialize the same directed sender with 1,786
bytes terminated with `Invalid J1939 transport parameters`. It generated
no peer refusal. This is a local configuration boundary. The trailer
scenarios also passed the contested NAME and diagnostic comparisons.

## Implementation boundary

The [transport application](../../../../src/rodas/applications/canapp/J1939TransportApp.cc)
uses Classical extended frames, seven data bytes per sequence number and
a maximum of 255 data packets. A CAN FD controller does not change this
transport format. The J1939-22 assessment remains missing. Select the
intended edition, obtain its full transport and data-link provisions and
derive independent FD peer vectors before implementing the FD path.
The [historical July 2021 target](../../../../doc/project/evidence/standard/missing-sources.csv)
is retained pending that decision. No FD behavior has been inferred
from the Classical captures.

## Reproduction

Repeat the [two Linux comparisons](../43/README.md#source-and-reproduction)
with `--linux`. From the project root run the following in the release
environment for the additional sizes.

```bash
cd examples/automotive/j1939
unshare -Urn sh -c 'ip link add vcan0 type vcan && ip link set vcan0 up && python3 -c "from check_peer29 import check, linux
for size in (13, 111, 113, 1784):
    check(size, linux(size))"'
```

For the rejected input use the same directory and run
`rodas --release -u Cmdenv -f peer29.ini -c PeerTransfer -r 0 --result-dir=../../../out/r45/overflow '--*.source.app[0].payloadLength=1786B'`.
These auxiliary observations are separate from the [default checker runs](../45/executions.csv).
