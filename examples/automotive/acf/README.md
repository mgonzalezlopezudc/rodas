# How long can a CAN gateway wait?

**Use a 1 ms batch timer for this workload if the goal is to send the
fewest Ethernet frames while meeting a 2 ms deadline.** All ten updates
arrived in four frames. Waiting 4 ms put all ten in one frame, but even
the fastest delivery took 3.045 ms. For a tighter latency budget, a
72-byte payload limit delivered every update in under 0.9 ms using five
frames.

Two independent Controller Area Network (CAN) buses exchange data through
an Ethernet tunnel. A talker collects CAN records. A listener extracts
them and submits a new transmission for each one. The source receives
a local acknowledgement even when the Ethernet packet is later lost.

```mermaid
flowchart LR
    A[Source] --> B[First CAN bus]
    B --> T[Talker]
    T -->|Direct| L[Listener]
    T -->|Switched| Z[Zone switch] --> S[Backbone switch] --> L
    L --> D[Second CAN bus] --> R[Target]
    X[Optional rival] --> D
```

The [network](AcfNetwork.ned) selects one Ethernet path per run. Both
CAN buses operate at a nominal 500 kbit/s. Ethernet links run at
100 Mbit/s. The first application releases ten eight-byte Classical CAN
updates on ID `0x100`, starting at 1 ms and repeating every 400 µs.
Byte zero identifies updates 0 through 9. The 2 ms deadline runs from
application release to application receipt, with equality on time.
It is an experiment setting. It excludes any subsequent actuation.

## Compare the policies

These are single deterministic runs of [the configurations](omnetpp.ini)
with seed set 0, picosecond resolution and the
[extended INET build](../../../README.md#extended-framework). The
table uses identical source traffic and an idle destination bus unless
the row names competing traffic. Ethernet time is the service required
on the first link for the ten updates.

| Configuration | Flush rule or change | Updates per frame | Ethernet time | Slowest delivery | Late |
| --- | --- | --- | ---: | ---: | ---: |
| `Immediate` | Send on arrival | 10 singles | 68.80 µs | 477.97 µs | 0 |
| `Deadline` | Shorten the 1 ms wait to 250 µs for ID `0x100` | 10 singles | 68.80 µs | 727.97 µs | 0 |
| `HalfMillisecond` | Wait 500 µs | 5 pairs | 44.00 µs | 979.89 µs | 0 |
| `Size` | Flush at 72 bytes or 1 ms | 5 pairs | 44.00 µs | 879.89 µs | 0 |
| `Timer` | Wait 1 ms | 3 + 3 + 3 + 1 | 39.04 µs | 1,481.81 µs | 0 |
| `Competing` | Add five destination frames to `Timer` | 3 + 3 + 3 + 1 | 39.04 µs | 1,666.00 µs | 0 |
| `Switched` | Add two switches to `Competing` | 3 + 3 + 3 + 1 | 39.04 µs | 1,666.00 µs | 0 |
| `FullBatch` | Wait 4 ms | 10 together | 24.16 µs | 4,495.25 µs | 10 |

![Five wait budgets. Mean gateway wait grows from zero to 2,204.60 µs, total Ethernet service falls from 68.80 to 24.16 µs and the longest wait for CAN access grows from zero to 2,156 µs.](batch.png)

The plot uses the five direct-link timer budgets. The gateway wait is
the time from CAN ingress to batch closure, averaged over ten updates.
Ethernet service charges the captured frame including its frame check
sequence (FCS), eight bytes of preamble and delimiter, and twelve byte
times of interframe gap per transmission. For example, a single update
needs 66 captured bytes, or 6.88 µs with this allowance. The last panel
measures submission to the destination controller until it wins bus
access, including queueing behind earlier records. A zero here still
leaves the CAN transmission itself.

### Give different CAN identifiers different budgets

Each gateway instance represents one route. Set `ingressBudgets` on its
talker to limit how long individual identifiers can wait on that route.
For example, the [mixed traffic comparison](../policing/#how-much-time-should-the-gateway-reserve)
uses the following settings.

```ini
*.talker.gateway.maxWait = 2ms
*.talker.gateway.ingressBudgets = [{id: 0x100, budget: 1500us, reserve: 500us}, {id: 0x101, budget: 750us, reserve: 650us}]
```

The gateway subtracts the downstream reserve from the time remaining at
ingress. This gives `0x100` up to 1 ms and `0x101` up to 100 µs. An exhausted
budget closes the batch immediately. The earliest expiry of any buffered
record governs the whole batch. The existing `maxWait` and any applicable
`urgentWait` still cap the wait, so leaving `maxWait` at zero always forwards
immediately. The default empty list preserves the original timer policy.

Budgets are configured per numeric ID, with each ID allowed once. They do
not depend on source timestamps or on the experiment's scoring code.
Include time for presentation and downstream bus access in the reserve
when those delays matter.

### Follow update 0

| Event | Timer | Competing | Switched |
| --- | ---: | ---: | ---: |
| Source release | 1,000 µs | 1,000 µs | 1,000 µs |
| Talker receives CAN | 1,236 µs | 1,236 µs | 1,236 µs |
| Batch closes and Ethernet starts | 2,236 µs | 2,236 µs | 2,236 µs |
| Listener accepts the batch | 2,245.81 µs | 2,245.81 µs | 2,265.43 µs |
| Listener wins CAN access | 2,245.81 µs | 2,430 µs | 2,430 µs |
| Target receives update 0 | 2,481.81 µs | 2,666 µs | 2,666 µs |

The first three CAN arrivals occur at 1,236, 1,636 and 2,032 µs.
The first starts the timer. The other two share its expiry. The rival
starts sending ID `0x50` at 2,200 µs. Its first transmission occupies
the destination bus when the batch arrives on either Ethernet path.
Both listeners must wait until 2,430 µs, which absorbs the 19.62 µs
difference between the paths for this update. Other release phases can
give a different result.

## Reproduce the comparison

From the repository root, set `INET_ROOT` to the prepared INET checkout
and use OMNeT++ 6.5.0. The comparison used extended INET tree
`a89dc9f21ee31a6dc6c08a23764506a74545fb8c` in release and debug, and
stock INET 4.8.0 revision `d32fbda99f64004f9797f40da6626b1b390cf033`
in release. Across these builds all 100 capture files matched byte for
byte and the checker printed identical timing and delivery summaries.

```bash
source setenv
make -j4 MODE=release
MODE=release tests/run-test tests/unit/AcfCan_1.test
python3 examples/automotive/acf/check.py
```

The [checker](check.py) runs 25 configurations, prints its new results
directory under `out/` and keeps each run's log, scalars, vectors and four
captures. For the plot, use the Python environment with OMNeT++ Scave,
NumPy and Matplotlib. Substitute the printed directory for `out/acf-XXXX`.

```bash
python3 examples/automotive/acf/plot.py out/acf-XXXX out/batch.png
```

### Compare with an independent codec

The optional [reference program](open1722.c) uses the headers from
[COVESA Open1722 v0.9.8](https://github.com/COVESA/Open1722/releases/tag/v0.9.8).
The first invocation prints the two frozen examples used by the
[unit test](../../../tests/unit/AcfCan_1.test). The checker passes each
captured forward and reverse AVTP payload to the program for offline
decoding and re-encoding. It strips Ethernet headers, padding and FCS first.
The 25 configurations supplied 151 payloads per build.

```bash
mkdir -p out
git clone --depth 1 --branch v0.9.8 https://github.com/COVESA/Open1722.git out/Open1722
test "$(git -C out/Open1722 rev-parse HEAD)" = 714067b0134cf36f89464dbc6ec25529c0e189c7
cc -std=c11 -Wall -Wextra -Werror -I out/Open1722/include \
    examples/automotive/acf/open1722.c -o out/acf-peer
out/acf-peer
python3 examples/automotive/acf/check.py --peer out/acf-peer
```

For debug builds use `make -j4 MODE=debug`, `MODE=debug` on the unit
test and `--mode debug` on the checker. The peer program is independent
of the simulation build.

### Read a run

Use `source.pcap` and `target.pcap` to identify CAN records by identifier,
format, length and all data bytes. `sent.pcap` and `received.pcap` capture
both directions at the respective Ethernet endpoints. The checker compares
these files frame for frame and reconstructs expected Ethernet addresses,
EtherType and payloads from the CAN inputs. It does not recompute the FCS.

Compare the saved release captures with the [common CAN input](captures/source.pcap).
In the control, [four Ethernet frames](captures/Timer-sent.pcap) carry
[all ten updates](captures/Timer-target.pcap). With the channel disabled
for one batch, [three Ethernet frames](captures/Loss-sent.pcap) carry
[seven updates](captures/Loss-target.pcap). The missing sequence is 1.
The next CAN data field after `02 03 04 05 06 07 08 09` begins with `06`.

Use the vectors for timing. The application events are `packetSent` and
`packetReceived`. The intermediate events are `talker.ingress`,
`talker.gateway.batchSize`, `talker.ethernetStart`,
`listener.gateway.batchReceived`, `listener.gateway.canSubmitted`,
`listener.can.mac.canArbitrationWon` and `listener.confirmed`.
The last event records local transmission confirmation. The checker
matches application events by surviving update order after comparing
the complete CAN traces. This assumes one ordered forward flow. Batch
ordinal within a run distinguishes packets even when stream sequence
numbers repeat.

As a negative control, changing the same data byte in both Ethernet
captures of a copied `Timer` run still failed the independent payload
comparison. Separate copies with a changed destination CAN identifier
or a first receipt 1 ps beyond the 2 ms limit also failed. The original
run passed again.

To see exactly when the fault takes effect, enable the scenario
manager's trace for a single run. In `Loss` it sets `disabled` to true
at 3 ms and false at 4 ms. Use `Restart` or `ListenerRestart` to trace
the gateway operations instead.

```bash
mkdir -p out
run=$(mktemp -d "$PWD/out/acf-fault-XXXXXX")
(cd examples/automotive/acf && rodas --release -u Cmdenv -c Loss -r 0 \
    --cmdenv-express-mode=false --cmdenv-event-banners=true \
    '--*.scenarioManager.cmdenv-log-level=trace' --result-dir="$run") >"$run/run.log"
grep scenarioManager "$run/run.log"
```

## Wire profile and limits

The tunnel models a subset of [IEEE 1722-2025](https://standards.ieee.org/ieee/1722/11685/).
The byte evidence covers the selected Open1722
[time-synchronous control format (TSCF)](https://github.com/COVESA/Open1722/blob/714067b0134cf36f89464dbc6ec25529c0e189c7/include/avtp/acf/Tscf.h)
and [AVTP Control Format CAN records](https://github.com/COVESA/Open1722/blob/714067b0134cf36f89464dbc6ec25529c0e189c7/include/avtp/acf/Can.h).
The comparison establishes byte agreement on these inputs. Clause-level
conformance and live interoperability remain unverified.

* The [codec](../../../src/rodas/applications/automotive/gateway/AcfCan.cc)
  uses native Ethernet `0x22F0`, TSCF subtype 5, version 0, stream ID
  valid and timestamp valid. The 24-byte header includes an eight-bit
  sequence number, a 64-bit stream ID, a 32-bit presentation timestamp
  and a byte count for all records. Multibyte fields use network order.
* Each type 1 record takes 16 bytes plus data rounded up to four bytes.
  It carries a five-bit bus number, base or extended identifier, FD,
  bit rate switch and error state indicator flags, padding count and
  valid 64-bit CAN ingress timestamp. Length counts four-byte words
  including the record header. Data length follows from length and pad.
  Classical data uses 0–8 bytes. FD also admits 12, 16, 20, 24, 32, 48
  and 64 bytes. Remote requests, CAN XL, raw DLC distinctions for the
  same data length and other ACF types are outside the profile.
* One ideal clock supplies both timestamps, truncated to nanoseconds.
  The [presentation time](https://www.autosar.org/fileadmin/standards/R24-11/CP/AUTOSAR_CP_SWS_IEEE1722TransportLayer.pdf#page=15)
  is batch closure plus `presentationDelay`, modulo 2³² ns. The listener
  resolves the nearest epoch, assuming the actual difference is below
  2³¹ ns. A late batch goes to CAN immediately. A future batch waits
  until presentation. If all waiting slots are occupied, the listener
  discards the newly arriving future batch. `presentationWait` reports
  the scheduled delay on admission. A crash can interrupt it.
* Each [endpoint](../../../src/rodas/applications/automotive/gateway/AcfCanGateway.ned)
  maps one bus and one stream per direction. Duplex mode requires
  distinct numeric CAN IDs and streams in opposite directions. A route
  mismatch or decoding failure rejects the entire batch. Sequence gaps
  are diagnostic. The listener neither reorders by sequence nor filters
  duplicates. Each CAN controller arbitrates and handles errors locally.
  The tunnel carries the source error state, and the transmitting
  controller supplies its own state on the second bus.

## Boundary and fault cases

The payload budget includes the TSCF header and record padding.
A full batch closes immediately. An incoming record that would overflow
a partial batch closes it first, unless that record cannot fit even by
itself, in which case the gateway rejects the record. Each accepted
record can shorten the pending expiry. The earliest expiry wins, including
a tie with a new arrival. Stop and crash clear both pending buffers.

| Configuration | Stimulus | Observable outcome |
| --- | --- | --- |
| `Before`, `Boundary`, `After` | Second ingress 1 ps before, exactly at or 1 ps after 400 µs | One pair before expiry, two singles otherwise |
| `Overflow`, `TooSmall` | 71 or 47 bytes available | Nine overflow flushes and one final timer, or ten rejected records |
| `Loss` | Disable the talker's outgoing channel from 3 to 4 ms | Batch 1 closes at 3.430 ms without transmission. Updates 3–5 disappear. Updates 6–9 arrive |
| `Wrap` | Start at sequence 254 | 254, 255, 0, 1 and onward without a gap |
| `Restart` | Crash talker gateway at 3 ms, restart at 3.1 ms | Pending updates 3 and 4 disappear. Sequences 0, 0, 1 reach the listener |
| `Presentation`, `TimestampWrap` | Present 100 µs after immediate closure, including a wait spanning 2³² ns | First wrap-case submission at 4.295036 s for wire timestamp 68,704 ns |
| `ListenerRestart` | Crash listener gateway at 1.28 ms, restart at 1.4 ms | Pending update 0 disappears. Updates 1–9 arrive |
| `Capacity` | One slot and 600 µs presentation delay | Only updates 0, 2, 4, 6 and 8 arrive |
| `WrongBus` | Listener expects bus 2 instead of 1 | Ten rejected batches and no destination updates |
| `Duplex` | Reverse ID `0x200` on stream 2 at 6 ms | One reverse update alongside ten forward updates on stream 1 |
| `Padded`, `ExtendedFd`, `MaximumFd` | Three Classical bytes, 12 extended FD bytes or 64 base FD bytes | All ten data records preserved in each case |

The buffer unit test also injects records directly every 100 µs. Its
0, 250, 500 and 1,000 µs budgets produce ten singles, 3 + 3 + 3 + 1,
five plus five and one batch of ten. The network experiment uses measured
CAN ingress times. A 250 µs budget expires before the second update
reaches this gateway.
