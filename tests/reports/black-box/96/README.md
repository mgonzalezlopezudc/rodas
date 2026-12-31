# Review 96 · R-tag decoding at the recovery timeout

At the 12 ms timeout, Individual vector recovery reset before processing a
packet with the same timestamp and accepted the repeated sequence number.
The same input was discarded one timer tick earlier and accepted one tick
later. A separate run crossed from 65535 to 0 with recovery history active
and suppressed late replays.

The [fixture](../../../module/TsnTaggedRecovery.test) supplies bytes at the
input of INET's R-tag header checker, where the tag protocol identifier
(TPID) has already been consumed. The supplied bytes contain the reserved
field, the big-endian sequence number, the following EtherType, and a
46-byte payload with an arrival marker. At the merger's ingress signal the
probe checks the sequence indication, restored IPv4 protocol indication,
payload, arrival time and number of timed resets already observed. At the
output it checks exact payload identity and arrival time. Each case uses
one preidentified member stream and a two-position recovery history, with
observation through 25 ms.

## Timeout boundary

The acceptance of 0x1234 at 2 ms starts a 10 ms timer at 1000 ticks per
second. The fixture queues every input event during initialization. The
checker pushes directly into recovery at the input event, so an input
queued first would win the tie if both events had equal priority.

| Time of the repeated packet (ms) | Forwarded at (ms) | Timed resets (ms) | Duplicate count |
| ---: | --- | --- | ---: |
| 11 | 2 | 21 | 1 |
| 12 | 2, 12 | 12, 22 | 0 |
| 13 | 2, 13 | 12, 23 | 0 |

At 11 ms, the duplicate restarts the Individual recovery timer before
its original deadline. At 12 ms, the ingress check requires the reset to
have occurred already, and the next reset at 22 ms confirms the accepted
packet started a fresh interval. The corresponding interval starts at
13 ms in the final case.

Expiry, reset and the first acceptance after a reset follow
[IEEE 802.1CB-2017](../../../../doc/project/evidence/standard/ieee/802.1cb-2017/sources.csv)
§§7.4.3.2.4 and 7.4.3.3 and
[IEEE 802.1CBdb-2021](../../../../doc/project/evidence/standard/ieee/802.1cbdb-2021/sources.csv)
§7.4.3.4. The ordering of events at the same simulation timestamp is
an extended INET convention tested here with default-priority arrivals.
A release-mode control moved only the tied packet ahead of the timer
by assigning it scheduling priority −2. The ingress check failed
at 12 ms after observing zero timed resets where it required one.

## Wraparound with active history

With a 100 ms timeout, arrivals at 2 through 8 ms carry 65535, 0,
65535, 1, 65535, 2 and 0. The output contains precisely the arrivals
at 2, 3, 5 and 7 ms. The probe requires one duplicate, two rogues,
zero out-of-order counts and no timed reset. After 0 advances the
reference, replayed 65535 is a seen entry one position behind it.
The next replay of 65535 arrives two positions behind 1, on the
excluded boundary of the history window. The final replay of 0 is
two positions behind 2. The discard totals cover the run as a whole.

The sequence-space and window references are IEEE 802.1CB-2017
§§7.4.3.2.1 and 7.4.3.2.3 and IEEE 802.1CBdb-2021 §7.4.3.4.
The fixture checks the sequence extraction described in IEEE
802.1CB-2017 §7.8, Figure 7-4 and item c, for the supplied post-TPID
bytes. Ethernet ingress, TPID discrimination, other reserved field
values, tagging on transmission and sequence generation are outside
this fixture. [Review 92](../92/README.md) has timer-reload controls
with the same inputs to Individual and shared recovery directly at
the merger.

## Reproduction

All four cases passed in release and debug with extended INET based
on `413f502e0db5d3bb6f1e8c37e8776fc2a9fea551`. Select a matching
extended INET and RODAS build, then run from the project root.

```bash
export TMPDIR="$PWD/out"
source setenv
unset OMNETPP_NED_PACKAGE_EXCLUSIONS
MODE=release tests/run-test tests/module/TsnTaggedRecovery.test
MODE=debug tests/run-test tests/module/TsnTaggedRecovery.test
```

The tested fixture's SHA-256 is
`cc4ea4fd3375375012ea352273d7af2dc81594e550b3a4d8660737086b5b6186`.

The [execution ledger](executions.csv) records both commands and the [input manifest](dependencies.csv) identifies the tested sources.
