# When can a waking CAN controller acknowledge a frame?

A controller that starts asleep misses the frame that wakes it, even when
its startup delay is zero. In this experiment a sender on port 0 tries to
send one frame with identifier `0x100` at 1 ms. The receiver on port 1 can
acknowledge a later attempt. A passive monitor on port 2 cannot acknowledge.

After [building RODAS](../../../README.md#build-on-linux), run
`python3 examples/automotive/readiness/check.py` at the repository root.
Add `--mode debug` to use a debug build. Each invocation prints a fresh
`out/readiness-*` directory containing the logs and vectors.

| Configuration | ID / mask | Startup | Observed by 5 ms |
| --- | --- | --- | --- |
| Wake | `0x100/0x7ff` | 600 µs | Ready at 1.6 ms. Port 1 acknowledges on attempt four. |
| Immediate | `0x100/0x7ff` | 0 | Ready at 1 ms. Port 1 acknowledges on attempt two. |
| NoMatch | `0x101/0x7ff` | 600 µs | Still asleep after 17 attempts. No ACK, delivery or confirmation. |

The filter compares the winning identifier at arbitration resolution.
It models an ideal wake indication. Receive acceptance filtering is
independent. The bus records which controllers can participate at frame
start. Reaching readiness partway through a frame cannot make its receiver
acknowledge, deliver or count receive errors on that attempt.

`canControllerSleeping` falls when startup begins. `canControllerReady`
rises when the delay expires. `canAckContributor` reports the port that
contributes an ACK. Compare its timestamp with the final arbitration
attempt, the two deliveries and the sender's confirmation. The confirmation
identifies the packet tree. The 5 ms observation window gives no eventual
delivery bound for the unmatched case.

Controllers start ready by default. Local callers can use
`CanMac::requestWake()` and `requestSleep()`. Sleep requires an idle bus
and no pending local bid or transmission. The [door example](../unlock/)
connects the return to sleep to network management. The model omits
transceiver bit decoding and measured device power.
