# Three controllers on a CAN bus

At 1 ms the powertrain, body electronics and diagnostic tester all try to
send. The tester waits through two transmissions before it gets a turn. In
another run the tester sends a single message and the body controller counts
eleven frames.

Run the same [network](CanBusExample.ned) five ways. Each electronic control
unit (ECU) is a `CanNode`. Its `CanApp` submits messages to a queue, `CanMac`
competes for access and `CanPhy` calculates frame timing. One `CanBus`
connects the three ECUs.

After [building and activating RODAS](../../README.md#build-on-linux), run
these commands from `examples/can`. Each [configuration](omnetpp.ini)
uses a 100 ms observation period, run 0 and seed set 0.

```sh
for c in ClassicalCanArbitration CanFdMixedRate CanXlHighPayload \
         ErrorConfinementAndBusOff IsoTpDiagnostics; do
    rodas --release -u Cmdenv -c "$c" -r 0
done
```

## Who goes first?

In `ClassicalCanArbitration`, all three applications release a frame at
1 ms, then every 10 ms. The bus compares identifiers as a sequence of
bits. A controller that loses arbitration waits for the next opportunity.

![The diagnostic frame waits through two other transmissions before it wins.](../../doc/src/users-guide/figures/can-first-round.svg)

The powertrain, body and diagnostic controllers lose 0, 10 and 20 bids
respectively. Each application receives 20 frames. Losing a bid costs time
even when every frame arrives. [Reading a simulation result](../../doc/src/users-guide/ch-reading-results.rst)
shows how to get the 718 µs elapsed time for the diagnostic frame.

## How long does a larger payload occupy the sender?

In the next two runs only the powertrain sends. Both arbitrate at 500 kbit/s.
CAN with flexible data rate (FD) sends the data at 2 Mbit/s. CAN XL uses
10 Mbit/s. Compare the powertrain controller's `canTxDelay:mean` with
`packetReceived:sum(packetBytes)` at either receiving application.

| Configuration | Bytes per frame | Period | Mean delay to confirmation | Bytes per receiver |
| --- | ---: | ---: | ---: | ---: |
| `CanFdMixedRate` | 64 | 5 ms | 329.5 µs | 1,280 |
| `CanXlHighPayload` | 2,048 | 10 ms | 1,878.8 µs | 20,480 |

The XL frame carries 32 times as many bytes. Even with the faster data
phase, it takes longer to finish. Both the frame length and the send
period change here. Use the [arbitration showcase](../../showcases/can/arbitration/doc/index.rst)
to examine delivery under contention.

## What happens after repeated errors?

In `ErrorConfinementAndBusOff` the powertrain application sends one
frame. Its transceiver injects errors into the first attempt and 31
retries. Follow `canTec`, the transmit error counter, and `canErrorState`
on `powertrainEcu.can[0].mac`.

| Time | Counter | Interpretation |
| ---: | ---: | --- |
| 3.270 ms | 128 | The controller becomes error passive. It can still try to transmit. |
| 6.036 ms | 256 | It goes bus-off and stops participating. |
| 8.864 ms | 0 | It has observed enough idle bits to rejoin. |

The failed payload never arrives. The controller has no successful send
from which to calculate a mean delay, so `canTxDelay:mean` is `nan`.
The diagnostic application receives all ten frames from the body ECU.
Compare the [error confinement showcase](../../showcases/can/errorconfinement/doc/index.rst),
where different traffic changes the time needed to rejoin.

## Why does one diagnostic message produce eleven frames?

In `IsoTpDiagnostics` the tester sends 512 bytes using the ISO transport
protocol (ISO-TP) over CAN FD. `IsoTp` on the powertrain ECU allows four
Consecutive Frames at a time and requests a 2 ms minimum separation.

```mermaid
sequenceDiagram
    participant T as Diagnostic tester
    participant P as Powertrain ECU
    T->>P: First Frame with length 512 and 62 data bytes
    P->>T: Flow Control allowing four frames
    T->>P: Frames 1–4 carry 252 data bytes
    P->>T: Flow Control allowing four more
    T->>P: Frames 5–8 carry the final 198 data bytes
    Note over P: Deliver one 512-byte message
```

The body ECU observes the nine data frames and two Flow Control replies.
Check `packetReceived:count` at `bodyEcu.app[0]` (11 frames) and at
`powertrainEcu.app[0]` (one reassembled message). To inspect the body
ECU's capture with TShark, run

```sh
tshark -n -r results/isotp_diag.pcap -T fields \
    -e frame.number -e frame.time_relative -e can.id -e can.len
```

Identifier 2016 (`0x7E0`) carries data and 2024 (`0x7E8`) carries replies.
The last frame arrives **16.556 ms** after the first. The first timestamp
is already the end of the First Frame at the observer. The shorter
[ISO-TP showcase](../../showcases/can/isotp/doc/index.rst) sends 256
bytes and needs only one block of four Consecutive Frames on CAN FD.
