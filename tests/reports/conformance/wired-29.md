# Directed J1939 transport and receive timestamps

The [directed transport checker](../../../examples/automotive/j1939/check_peer29.py) compares every captured CAN identifier and data byte in order against an [independent Linux CAN_J1939 trace](../../../examples/automotive/j1939/linux-29.txt). The six cases cover the lower bound for transport, packet boundaries, a larger exchange and the 255-packet limit. Linux ran on kernel `7.0.0-44-generic` in an isolated virtual CAN network. A fresh live run reproduced the recorded sequences.

| Announced bytes | Frames | Result |
| ---: | ---: | --- |
| 8 | 2 | Refused by the receiver |
| 9 | 5 | Two data packets, padded final packet |
| 14 | 5 | Two full data packets |
| 15 | 6 | Three data packets |
| 112 | 19 | Sixteen data packets |
| 1785 | 258 | 255 data packets |

For eight bytes the request to send contains `100800020200ef00`. The reverse abort contains `ff05ffffff00ef00`, with reason 5. The receiver records one failure and no completed reassembly. Abort emission remains opt-in. The five successful exchanges check both the receiver's reassembled length and the sender's completion length. The 295 frames establish agreement for these inputs. The checker does not compare Linux timing or read back the delivered application buffer.

## Two times for one receive path

A frame reaches the MAC before a buffered receiver indicates it to the application. In [this configuration](../../../examples/automotive/j1939/peer29.ini) the receiver clock runs 200 µs ahead of simulation time. An arrival at simulation time 1 ms therefore has a local timestamp of 1.2 ms. After 50 µs in the buffer, the indication has a local timestamp of 1.25 ms. The MAC records both local times and reports residence separately in simulation time. The checker compares ordered samples to the capture with a 1 ps numerical tolerance. This neither measures physical clock precision nor associates each signal with an explicit packet identity.

## Reproduction and limits

The default comparison works without a kernel peer. The second command needs Linux with user and network namespaces, virtual CAN and J1939 support.

```bash
python3 examples/automotive/j1939/check_peer29.py
unshare -Urn sh -c 'ip link add vcan0 type vcan && ip link set vcan0 up && python3 examples/automotive/j1939/check_peer29.py --linux'
```

The [earlier abort analysis](wired-28.md) and this comparison use Linux as an implementation reference. The adopted SAE transport requirements remain unresolved. The [J1939-22 source review](questions-28.md) distinguishes the historical 2021 entry from the 2022 edition. Without the normative FD transport and data-link rules, the Classical exchange cannot justify an FD implementation.
