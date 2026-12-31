# Review 37 · Duplex links, bridge admission and clock recovery

The 100 Mbit/s link between switch port 1 and server port 0 carried opposite
transmissions concurrently. Changing only the server launch offset separated
the intervals. The [new checker](../../../misc/automotive/check_duplex.py)
observes physical-layer transmit and receive durations and packet lengths
on both ends of this simulated link, then checks the lengths at both sinks.

| Server launch | Bridge transmission | Server transmission | Result |
| ---: | ---: | ---: | ---: |
| 1,013 µs | 12.64 µs | 13.44 µs | 12.33 µs overlap |
| 1,040 µs | 12.64 µs | 13.44 µs | 14.67 µs gap |

The frames occupy 1,264 and 1,344 bits. Each receive interval follows its
transmit interval by 50 ns. Both builds gave the same result. This supplies
digital evidence for [IEEE 802.1DG-2025 §5.3](../../../../doc/project/evidence/standard/ieee/802.1dg-2025/requirements.csv).
Two frame lengths cannot establish byte integrity, electrical operation or
full-duplex behavior at other loads.

The [bridge checks](../../conformance/tsn-30.md) again matched all 192 and
256 indexed paths on five- and ten-port bridges. The sources are staggered,
so these results leave simultaneous all-port capacity open. The
[64-stream test](../../../misc/automotive/check_tsn29.py) changes the last
payload from 100 to 101 bytes and observes admission or drop at its own gate
and sink. Separate VLAN controls and the registration fixture distinguish
delivery via a default route from a classified stream.

The [clock checks](../../conformance/clock-30.md) repeated path identity,
loop rejection, selection and recovery observations. In the
[interrupted timing run](../34/executions.csv) the zone error reached
−57.5 µs and samples 39–42 were late. The stable-clock control recorded
zero error at all six samples and no late samples. Treat this as a configured
outage experiment. Extend it with simultaneous policer traffic and a
handover before making a combined timing claim.

[Commands and outcomes](executions.csv) · [Dependencies](dependencies.csv) ·
[Input hashes](inputs.sha256) · [Reproduction](../34/README.md)
