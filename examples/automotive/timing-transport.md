# Clock recovery and J1939 transport

**A synchronization alarm can arrive after the affected commands.**
Four wheel samples exceeded 1.14 ms before the switch declared a timeout.
In a separate CAN experiment, sending a 20-byte record in a short burst
delayed two brake commands beyond 350 µs. Spacing the data packets out
delayed only one. Both thresholds are sensitivity choices for these runs.

See the [walkthrough and packet captures](../../showcases/automotive/communications/doc/timing.rst)
for the two wheel departures and the second brake frame. The
[verification report](../../tests/reports/black-box/14/README.md)
identifies the inputs, framework revisions and limits.

## Reproduce the results

Use the [Linux setup](../../README.md#build-on-linux) with stock or extended
INET. From the repository root, run

```bash
source setenv
make MODE=release -j4
python3 examples/automotive/check_timing_transport.py
```

The [checker](check_timing_transport.py) prints a fresh directory under
`out/`. Open a configuration's `run.log` for application events and its
`.vec` file for timestamps in seconds. Every CAN run also produces
`transport.pcap` at a separate monitor. All comparisons use run 0, seed
set 0 and picosecond simulation resolution. Each row describes one run.
There is no traffic simulator or external peer in the simulation loop.

## What happens between time updates?

[TimingNetwork](diagnostics/TimingNetwork.ned) adds a dedicated
grandmaster to the [scheduled zone](diagnostics/zonal.ini). This clock
sends generalized Precision Time Protocol (gPTP) updates to port `eth5`.
The gate on `eth0` uses the zone's local clock. The sensor creates 113
samples at 10 ms intervals from 25 through 1,145 ms. The run ends at
1,150 ms. The 1,140 µs threshold was chosen near the 1,130.33 µs stable
baseline to expose small changes. No sample exceeds the usual 2 ms limit.

| [Configuration](diagnostics/timing.ini) | Change at 300 ms | Timing link interrupted | Clock error at 875 ms | Maximum delay | Late / missing |
| --- | --- | --- | ---: | ---: | ---: |
| SyncControl | −100 ppm | No | 0 µs | 1,136.92 µs | 0 / 0 |
| SyncOutage | −100 ppm | Yes | −57.5 µs | 1,143.92 µs | 4 / 0 |
| SyncStable | None | Yes | 0 µs | 1,130.33 µs | 0 / 0 |

For clock error, subtract the simulation timestamp from the local time
reported by `zone.clock.timeChanged`. A rate error of −100 parts per
million (ppm) accumulates 57.5 µs of lag in 575 ms without correction.
For application delay, subtract each creation time from the corresponding
actuation time. Keep the sample ID when matching the two. The queue
vectors carry lengths, so the checker correlates the 113 wheel entries
and departures by order.

The interrupted runs disable the grandmaster's outbound channel from
295 to 810 ms. The last complete update before the gap is at 250.01493 ms.
Four expected updates are missing. The
[receipt observer](../../src/rodas/clock/ObservedStepClockServo.ned)
reports loss at 625.01493 ms and restoration at 875.01493 ms. Look at
`zone.gptp.clockServo.syncOffset` just before the correction. In
`SyncOutage` the offset is −57.51 µs. At the same timestamp, the last
`timeChanged` value shows zero error. The next update still corrects a
1 µs lag as the frequency estimate catches up.

IEEE 802.1AS-2020 §11.5.2.3 gives an initial logarithmic interval of −3
(125 ms). Section 10.7.3.1 gives a receipt timeout of three intervals.
The interval stays fixed here, so the transition to a slower Sync rate
addressed in Cor 1-2021 does not arise. INET applies its step correction
on a completed update. RODAS starts a timer on the simulation timeline
after the first correction, resets it on each subsequent update and gives
a same-tick update precedence. This local observer leaves the previous
compensation in place. The experiment fixes the master and port roles.
It does not exercise master selection or establish IEEE conformance.

## How long does a record occupy the bus?

[TransportNetwork](j1939/TransportNetwork.ned) uses Classical CAN at
500 kbit/s. The [transport application](../../src/rodas/applications/canapp/J1939TransportApp.ned)
models a single parameter group transfer, separate from ISO-TP and
the single-frame `J1939App`. The record contains bytes `00` through
`13` in hexadecimal. The parameter group number (PGN) is `0xef00`,
the source address is `0x80` and the destination is either global
(`0xff`) or `0x20`. These are synthetic data and static addresses.

A broadcast announce message (BAM) gives the length, packet count and
PGN. Each data frame carries a sequence number and up to seven record
bytes. The last frame contains six bytes and one `ff` padding byte.
For directed delivery the source requests permission to send. The target
grants a block of packets, then acknowledges the complete record.
Reassembly measures delivery at the target. Sender completion follows the
final CAN confirmation for broadcast or the peer acknowledgement for
directed delivery. A broadcast sender cannot infer reception from its
own completion.

| [Configuration](j1939/omnetpp.ini) | Transport frames observed | Target outcome | Brake misses / missing |
| --- | ---: | --- | ---: |
| BrakeOnly | 0 | No record sent | 0 / 0 |
| Bam | 4 | 20 bytes at 152.116 ms | 1 / 0 |
| Directed | 6 | 20 bytes at 2.862 ms | 2 / 0 |
| TwoBlocks | 7 | Grants for two packets and one packet, delivery at 3.146 ms | 2 / 0 |
| Minimum | 5 | 9 bytes at 2.364 ms | 2 / 0 |
| Maximum | 258 | 1,785 bytes at 72.188 ms | 2 / 0 |
| NoGrant | 1 | Target expects address `0x21`. Source times out at 11.282 ms | 1 / 0 |
| OutOfOrder | 5 | Injected packet 2 arrives first. Target fails at 10.280 ms | 1 / 0 |

All times in the table are relative to simulation start. The transfer
starts at 1 ms. The four 8-byte brake frames use base identifier `0x100`,
start at 1.1 ms and repeat every millisecond. Observe through 180 ms.
The 50 ms broadcast gap starts at CAN confirmation. Directed packets
have no added gap. A local inactivity watchdog defaults to 750 ms and
uses 10 ms for `NoGrant`. These settings specify the experiment.

### Recreate the independent reference

The [Linux J1939 socket guide](https://docs.kernel.org/networking/j1939.html)
describes the 9–1,785 byte transport range and the roles of the two peers.
The [recorded exchange](j1939/linux-7.0.txt) comes from two Linux sockets
and a raw frame listener on an isolated virtual CAN interface. On a
Linux host with J1939, `vcan`, user namespaces and `ip` available, run

```bash
unshare -Urn sh -c 'ip link add vcan0 type vcan && ip link set vcan0 up && python3 examples/automotive/j1939/peer.py' >out/linux-j1939.txt
diff -u examples/automotive/j1939/linux-7.0.txt out/linux-j1939.txt
```

Only the two 20-byte exchanges use this peer as the frame oracle. The
checker compares ordered 29-bit identifiers and eight data bytes after
separating the brakes. Linux wall-clock timing is excluded. The other
cases test RODAS behavior. The [SAE J1939-21 scope](https://saemobilus.sae.org/standards/j193921_202205-data-link-layer)
identifies the data link standard. Its full text was unavailable for
clause-level verification. The model omits dynamic address claiming,
concurrent transfers, retries, pause grants, on-wire aborts and extended
transport. The comparison establishes byte agreement for these captures
only.
