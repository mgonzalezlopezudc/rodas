# How much burst traffic can a zone admit?

The extra camera sent 182 packets in 20 ms. With first-in first-out service,
three of the 13 wheel commands missed their 2 ms deadline. Policing admitted
66 camera packets and all wheel commands arrived on time. Strict priority
also saved the wheel commands and delivered all 182 packets, but left a
96-frame peak queue. Choose between these policies based on whether the
other flows can tolerate a backlog or the camera can tolerate drops.

Run from the root with a built RODAS library and its environment active.

```sh
python3 examples/automotive/policing/check.py
python3 examples/automotive/policing/check.py --mode debug
```

The checker writes 43 runs beneath the printed directory in `out/`.
`results.csv` includes delivered extra camera payload bytes per second
averaged over the whole 150 ms run. For each filtered run, the checker compares
the recorded rejection times and reasons with an independent calculation
from arrival length, gate phase and token balance. It writes the observed
decisions to `drops.csv`. The admission filter distinguishes oversize frames
from downstream back pressure, which the periodic gate causes here. The
label filter records the meter's rejected colour. These interpretations
depend on the configured filter chain, and the arrival times distinguish
frames within this single stream.

## Follow one packet

[CameraNetwork](CameraNetwork.ned) extends the [wheel experiment](../diagnostics/zonal.ini).
A packet from the added camera enters switch port eth5. UDP destination
1002 on this port identifies the extra stream. The camera, radar, wheel
traffic and optional [CAN tunnel](../acf/) share the 100 Mbit/s eth0
output. The original camera offers 1,200 payload bytes every 200 µs.
With 46 bytes of headers and FCS and 20 byte times for preamble and gap,
that consumes 50.64 Mbit/s. The extra stream offers the same size every
110 µs from 53 ms until 73 ms, about 92.07 Mbit/s while active.

1. The ingress filter sees 1,228 bytes including UDP and IPv4. A packet
   longer than this maximum service data unit is rejected. An optional
   gate admits only the first 500 µs of each millisecond. Arrivals 1 ps
   before and after the 53.5 ms closing edge give opposite decisions.
2. The [INET meter](https://inet.omnetpp.org/docs/showcases/tsn/streamfiltering/tokenbucket/doc/index.html)
   starts with 2,456 bytes of credit. At 32 Mbit/s, 440 bytes return
   between arrivals. After the first two admissions 440 bytes remain.
   The third arrival has 880 bytes available and is dropped. In `Refill`
   the spacing is 153.5 µs, so exactly 614 bytes return and indices
   0, 1, 2, 4 and 6 pass. Gate boundary controls use 100 Mbit/s.
3. At egress, priority code point 4 separates the wheel stream in
   `Priority`. `Gates` gives the higher class the final 100 µs of each
   millisecond. `LateMeter` changes the cycle to 2.5 ms. Dropping extra
   traffic cannot reopen a closed wheel gate.

## What reached the receivers?

The table shows release results with extended INET. Queue peaks are
for the whole output. Wheel age runs from sample creation to actuation.
All 13 wheel IDs arrived in order, even when late.

| Configuration | Extra delivered / rejected | Peak frames | Maximum wheel age (µs) | Late |
| --- | ---: | ---: | ---: | ---: |
| Quiet | 0 / 0 | 1 | 325.90 | 0 |
| Load | 182 / 0 | 96 | 8,627.98 | 3 |
| Meter | 66 / 116 | 3 | 427.18 | 0 |
| Priority | 182 / 0 | 96 | 414.70 | 0 |
| PriorityMeter | 66 / 116 | 3 | 427.18 | 0 |
| Gates | 182 / 0 | 132 | 1,193.05 | 0 |
| GatesMeter | 66 / 116 | 8 | 1,163.77 | 0 |
| LateMeter | 66 / 116 | 5 | 2,715.90 | 13 |

Moving the burst to 58–78 ms still gave three misses without the meter
and zero with it. All 150 radar packets and 749 of 750 ordinary camera
packets had arrived by the cutoff. The final ordinary camera packet was
still in flight. No loss is inferred from that difference.

## Can the tunnel wait?

In the joint runs ten numbered CAN frames leave the application every
400 µs starting at 60 ms. Source and destination captures agree. Each
deadline runs from generation to destination CAN application receipt.
The passing waits below are discrete observations, with no interpolation.

| Extra camera | Policing | Tested waits with all ten within 2 ms (µs) |
| --- | --- | --- |
| Off | Off or on | 0, 250, 500, 1000 |
| On | Off | None |
| On | On | 0, 250, 500, 1000 |

A 4,000 µs wait missed all ten in every case. The unpoliced burst missed
all ten even at zero wait. The wheel deadline is measured separately.

## How much time should the gateway reserve?

Suppose a CAN update can spend 750 µs between the first gateway's CAN
ingress and the destination application. If we reserve 500 µs for the
remaining path, the gateway can wait 250 µs to fill the batch. In
`MixedTight`, the update actually takes 762.71 µs. It meets the gateway's
local batching limit but misses the application deadline because transmission,
queueing and CAN arbitration after closure take another 512.71 µs.

The five mixed runs use the same policed camera burst. Two updates with ID
`0x100` surround one with ID `0x101`, released at 60.4 ms. The outer updates
each have 1,500 µs from ingress and reserve 500 µs in the budgeted cases.
The middle update has 750 µs. These clocks start at **gateway ingress**,
so the results exclude the first CAN transmission. The earlier ten-update
comparison starts at application generation.

| Policy | Middle update reserve | Records per batch | Middle update latency | Late updates |
| --- | ---: | --- | ---: | ---: |
| `MixedImmediate` | — | 1, 1, 1 | 284.87 µs | 0 |
| `MixedFixed` | — | 3 | 1,410.55 µs | 1 |
| `MixedTight` | 500 µs | 2, 1 | 762.71 µs | 1 |
| `MixedBudget` | 650 µs | 2, 1 | 661.43 µs | 0 |
| `MixedExhausted` | 800 µs | 2, 1 | 532.71 µs | 0 |

In the fixed 1 ms batch both `0x100` frames reach the destination before
`0x101` because the second bus gives the lower CAN identifier priority.
The checker therefore uses the captured frame contents and destination
capture order to associate application receipt times with ingress times.
With a 650 µs reserve, the middle arrival brings the batch deadline forward
to 100 µs after its own ingress. A reserve larger than the budget closes
the batch immediately. These are sensitivity choices for one release
pattern, not bounds on future traffic.

The camera controls also vary the load independently. Shortening the burst
to 10 ms admitted 34 of 91 frames. Keeping 20 ms but increasing the spacing
to 200 µs admitted 66 of 100. At the higher gate-control rate, advancing
the gate phase by 250 µs changed admissions from 91 to 90 of 182. All wheel
commands met their deadline in these three extended release runs.

## Standards boundary

IEEE 802.1DG-2025 §5.7 points to the IEEE 802.1Q stream filtering and
metering functions. This experiment uses the non-latching maximum size
decision (§8.6.5.3.1 of 802.1Q-2022), a periodic stream gate (§8.6.5.4)
and a simplified two-colour meter in place of the complete §8.6.5.5
function. Gate timing is a scenario choice. Acceptable frame types,
administrative counters, excess rate and burst, yellow marking and coupling
are outside this comparison. It establishes no full automotive profile claim.
