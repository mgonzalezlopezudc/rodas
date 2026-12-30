# Logical CAN network management and an unlock request

Run `python3 examples/automotive/management/check.py` from the repository root
after activating `setenv` and building release. It also checks the companion
[trailer experiments](../trailer/README.md). The original management configurations
use the same three CAN controllers and a listen-only monitor. Every controller
has one CAN receiver, and management and service messages are distinguished by
identifier. The monitor records the actual bus frames.

The body submits request 1 at 1 ms and sends a command on ID `0x500` 3 ms
later. The lock responds on `0x501` if its logical NM state is active. Receipt
of the matching confirmation ends the measurement. The body and lock spend
50 ms each outside logical Bus-Sleep in the selective run. In `WholeWake`, the
unrelated ECU also spends 50 ms outside that state. In `Sleep`, it remains in
Bus-Sleep. In `Always`, all three are logically active throughout the 100 ms
interval. Each confirms the unlock in 3.494 ms. `NoPassiveStartup` demonstrates
an unanswered command, and `Restart` issues a new request during shutdown.

For a reproducible illustration only, the checker integrates 1 W while outside
Bus-Sleep and 0.1 W in Bus-Sleep, through the final open interval. It obtains
0.120 J, 0.165 J and 0.300 J for selective, whole and always active. These are
**logical-state weights**. The simulation keeps transceivers and ECU
power states unchanged. In particular every controller can still acknowledge a
frame even while its application is in Bus-Sleep. The unrelated ECU ignores the
wake indication under the selective policy. There is no hardware wake filter.
No physical energy or ACK suppression can be inferred.

`CanNmDemo` is a bounded experiment inspired by [AUTOSAR Classic R24-11
CanNm](https://www.autosar.org/fileadmin/standards/R24-11/CP/AUTOSAR_CP_SWS_CANNetworkManagement.pdf),
not a complete implementation. Its state vector uses 0 Bus-Sleep, 1 Repeat,
2 Normal, 3 Ready Sleep and 4 Prepare Bus-Sleep. A request enters Repeat,
starts the repeat and timeout timers, and submits a management frame immediately.
Subsequent submissions are 5 ms apart. At 20 ms it selects Normal if requested,
otherwise Ready Sleep. Release in Normal stops the cycle. Reception or a local
submission refreshes the 15 ms timeout. Expiry in Ready Sleep enters Prepare,
whose 10 ms wait enters Bus-Sleep. A request or an NM reception during Prepare
cancels the wait and enters Repeat. In Bus-Sleep a received NM frame emits a
wake indication. `passiveStartup` separately chooses whether to enter Repeat.
A held request keeps the network active. The initial always-active condition is
an experimental control, not an AUTOSAR startup transition.

The timeout is refreshed on transmission *submission*, not MAC confirmation.
With the default payload, node detection is disabled. Immediate transmission options, failures, boundary ordering,
communication control, real transceiver readiness, and full NM callbacks are
not modeled. This fixed request isolates CAN service latency. Follow the
[LIN trigger](../wakeup/) to supply the request number from a door or the
[UDP comparison](../recovery/) to start a second logical cluster. There
is no queue of concurrent requests or lock execution delay.

## Repeat requests and partial networking

`RepeatDetection` selects an eight-byte NM payload. At 24 ms the body
requests another repeat phase, which brings the lock back from Ready Sleep.
In `ClusterWake` the lock listens for a different cluster and stays asleep.
The [profile comparison](../../../tests/reports/conformance/autosar.md)
explains the bit layout and the matching and unmarked controls.

The `ConfirmedNm` and `UnconfirmedNm` configurations enable monitoring of CAN MAC acknowledgments using packet tree IDs. In the latter, all other controllers are listen-only, so the sender reports a timeout. `CoordinatorReady` sends and clears the coordinator sleep-ready bit; the peer records its indication and cancellation. Run `python3 check_autosar_next.py` from this directory to check these cases and the recovery example's UDP multicast capture. These experiments do not implement a full Nm coordinator or CanSM recovery.

## Timed cluster requests and a bounded coordinator gate

`ClusterExpiry` enables `pnClusterTimeout` for the lock. Received relevant
cluster bits acquire separate expiry times and each matching reception moves
its own deadline forward. In this example bits 1 and 2 expire separately;
this is a local request observation and does not implement a full AUTOSAR PNC
manager, routing, or the complete wake/sleep behavior of a cluster.

`CoordinatorWait`, `CoordinatorAbsent` and `CoordinatorCancel` enable a
single named peer's sleep-ready gate. The lock waits when its network timeout
expires until that peer reports ready; a subsequent local request cancels
sleep preparation. This deliberately small single-channel model does not
implement a multi-channel distributed coordinator or coordinated PNC shutdown.
The paired examples and their bounds are checked by
[`check_autosar27.py`](../authentication/check_autosar27.py).

For two peers, `CoordinatorGroup` sets `coordinatorPeerMask` so that bit
`n` selects CAN identifier `nmBase + n`. The lock needs both indications.
`CoordinatorGroupMissing` omits one and `CoordinatorGroupRevoked` clears
the earlier indication before the second arrives. In both cases the lock
remains in ready sleep. Run `python3 ../authentication/check_autosar28.py`
here to compare the capture with the [lock transitions](../../../tests/reports/conformance/autosar-28.md).
