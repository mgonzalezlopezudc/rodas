# Which warnings survive a contested reservation?

With no competitor, the rear car accepted all ten warnings. When the
front car heard the competitor before choosing its first resource, five
got through. The front car then missed further reservation announcements
while transmitting. On reselection it chose the occupied resource and
lost the remaining five. A hidden competitor caused ten losses.

This is an experimental resource-selection model inspired by NR-V2X
Mode 2. Use it to study slot allocation and sensitivity to interference.
The ITS-G5 comparison uses the RODAS radio stack. A comparison of
real-world radio performance requires a validated NR physical layer.

## Reproduce the 19 cases

Build with extended INET and SUMO. From the repository root, activate
the matching environment and run either command.

```sh
python3 examples/automotive/sidelink/check.py
python3 examples/automotive/sidelink/check.py --mode debug
```

[RadioComparison](RadioComparison.ned) submits ten distinct Decentralized
Environmental Notification Messages (DENMs) at 210 through 1,110 ms,
100 ms apart. They carry the same source ID 10 and sequence numbers
0–9. The checker compares all 54 encoded bytes at each release across
cases with the same initial positions. It matches accepted action IDs,
times and bytes at the rear car. The controller responds only in the
three driving cases. There is no physical lead-car brake in this window.

```text
front DenmService ─┬─ BTP-B → GeoNetworking → ITS-G5 → GeoNetworking → BTP-B ─┬─ rear DenmService
                   └─ encoded payload → SidelinkPool → slot decision ─────────┘         │
                                   ↑                                                    ↓
                           competing sender                                     hazard response → SUMO
```

The optional direct path carries the DENM payload without a BTP or
GeoNetworking header. It uses the same expiry and duplicate checks at
the receiving service. Only the front-to-rear payloads can be delivered
through this pool. Competing packets consume resources. The ITS-G5
baseline uses free-space propagation with front congestion control
disabled. Ordinary ITS-G5 traffic is outside the resource grid.

## Work through a slot

Use Release 18 as the reference for scope, particularly
[TS 38.214 V18.6.0 §8.1.4](https://www.etsi.org/deliver/etsi_ts/138200_138299/138214/18.06.00_60/ts_138214v180600p.pdf)
and [TS 38.321 V18.6.0](https://www.etsi.org/deliver/etsi_ts/138300_138399/138321/18.06.00_60/ts_138321v180600p.pdf).
The experiment keeps the 1 ms slot time associated with 15 kHz spacing.
The nominal 10 MHz study context is reduced to two logical subchannels.
Bandwidth, coding, control channels, power thresholds, HARQ and standard
selection timers have no physical realization here. [5G-LENA NR-V2X](https://5g-lena.cttc.es/blog/16/)
uses ns-3. This small standalone grid keeps the source and SUMO controller
inside the same OMNeT++ simulation. No external NR stack was validated.

* At each aligned release, the four candidate slots start 1–4 ms
  later. Resource `2*k + f` starts after `k+1` ms on subchannel `f`.
  Completion is one millisecond later. A packet may carry up to 128 bytes.
  Each station releases at 100 ms intervals and holds a choice for five
  transmissions. It then selects again, possibly choosing the same value.
* A nontransmitting station can learn a visible peer's next use of a
  decoded resource one period ahead. The deterministic selector starts
  at its preference and skips those predictions. The seeded selector
  draws uniformly from the remaining choices. Visibility is scripted.
* For a source transmission, record co-channel overlap even if the
  receiver is transmitting. Half duplex takes precedence over overlap,
  then the distance cutoff applies. The hard cutoff is 200 m unless
  overridden. There is no capture, fading or probabilistic error model.

In `Visible` the rival transmits on resource 0 at 111 ms. At 210 ms the
front chooses resource 1, which uses the same slot on the other frequency.
The rear receives at 212 ms. At 710 ms the front lacks a fresh prediction
and returns to resource 0. In `HalfDuplex` the rival is the receiver
itself. There are ten losses with zero co-channel overlaps.

## Read the results

A deadline miss is a loss or acceptance more than 3 ms after generation.
Age at 1.3 s uses the generation time of the latest accepted warning.
Without an acceptance the age is unknown. All thresholds are scenario
choices. Distances below are initial separations.

| Case | Separation (m) | Accepted / 10 | Longest loss run | Age (ms) | Misses |
| --- | ---: | ---: | ---: | ---: | ---: |
| Clear, G5 | 100 | 10 | 0 | 190 | 0 |
| Visible | 100 | 5 | 5 | 690 | 5 |
| Hidden, HalfDuplex | 100 | 0 | 10 | Unknown | 10 |
| ShortRange (80 m cutoff) | 100 | 0 | 10 | Unknown | 10 |
| Far | 250 | 0 | 10 | Unknown | 10 |
| FarG5 | 250 | 10 | 0 | 190 | 0 |

For hidden competitors with random selection, seeds 0–7 delivered
10, 6, 10, 10, 5, 10, 5 and 9 warnings. Deadline misses were 5, 4, 0,
0, 10, 5, 9 and 6. The reference checks legal held choices and derives
outcomes from them. It does not test the random distribution. The
distance contrast depends directly on the assumed cutoff.

With response enabled, the clear grid took 2 ms and ITS-G5 about 248 µs
for the first warning at 100 m. Both cars first slowed at the 400 ms
traffic sample and reached 10.5 m/s at 1.3 s. `DriveHidden` remained at
15 m/s. A smaller radio delay need not move the first SUMO sample.
