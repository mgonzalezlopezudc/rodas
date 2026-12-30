# Competing streams, lost beacons and directed CAN transfers

## Which class transmits first?

In the [TSN27 configuration](../../../examples/automotive/tsn27/omnetpp.ini), class 0 uses asynchronous traffic shaping (ATS), while classes 6 and 7 use credit-based shaping (CBS). Each receives nine packets at 50 µs intervals starting at 1 ms. The two CBS applications send different lengths. Swapping their UDP destinations changes which length enters each queue, while the arbitration order stays the same. The [checker](../../misc/automotive/check_ethernet28.py) compares lengths at queue arrival, departure and the three sinks.

| Destination assignment | Class 7 first departure | Class 6 first departure | Class 0 first departure |
| --- | ---: | ---: | ---: |
| Original, 99 bytes in class 7 | 1 ms | 1.01352 ms | 1.02696 ms |
| Swapped, 98 bytes in class 7 | 1 ms | 1.01344 ms | 1.02696 ms |

For example, the first 99-byte payload occupies 169 byte times after adding 50 bytes of encapsulation, eight for the preamble and delimiter and twelve for the interframe gap. At 100 Mbit/s that takes 13.52 µs. With a 10 Mbit/s idle slope, the transmitting class loses 90% of 1,352 bits of credit and the waiting class earns 10%. The checker compares both credit samples at the first handoff to within 0.001 bit. Removing one byte advances that handoff by 80 ns. The total duration of both frames is unchanged.

The ATS calculation charges 164 bytes at 2 Mbit/s, which gives 656 µs per packet. Each departure must fall between its calculated eligibility time and 41 µs later, excluding the upper bound. This allowance is specific to the experiment. Other classes also carry single packets. The observations establish the first decision and bounded departures for these inputs. Packet lengths cannot establish unique packet identity or all the identification and selection requirements in the [end-station assessment](pcs-28.md).

## When does PLCA status fall?

A quiet link can leave the INET control state unchanged, so the [state observer](wired-27.md#plca-status) alone can miss a loss of coordinator beacons. The optional `watchReceivedBeacons` mode on a non-coordinator restarts its timer on each received BEACON. It only reports status and has no control over medium access.

The [outage scenario](../../../examples/automotive/edge/loss.ini) disables the coordinator's outgoing link at 2.005 ms. At the first receiver, the last beacon arrived at 1.9981425 ms. The configured 13,009 µs hold therefore expired at 15.0071425 ms. After link restoration at 18 ms, the next beacon restored status at 18.0128245 ms. The other receivers saw the same sequence with 5 ns and 10 ns propagation offsets. Restoring the link at 8 ms kept all three statuses high through the gap. The assertions use the actual received command times. This experiment leaves dynamic PHY disable, management registers and electrical recovery open.

## Why can data follow an abort?

The [Classical J1939 application](../../../src/rodas/applications/canapp/J1939TransportApp.cc) can send and process connection aborts with `connectionAbort=true`. The default remains off. The directed receiver's default limit is 1,785 bytes. The command, reason values and little-endian parameter group number follow the [Linux v6.12 constants](https://github.com/torvalds/linux/blob/v6.12/net/can/j1939/transport.c#L26-L84) and [abort construction](https://github.com/torvalds/linux/blob/v6.12/net/can/j1939/transport.c#L682-L698). These are implementation comparisons. The [SAE edition review](questions-28.md#j1939-over-can-fd) explains the separate FD scope and source limitations.

| Scenario | Monitor or application observation |
| --- | --- |
| Refused | A 20-byte request at 1,280 µs exceeds the 19-byte limit. The receiver replies with `ff02ffffff00ef00` at 1,562 µs and the sender reports reason 2. |
| MissingGrant | Without a grant the sender times out at 11,282 µs. The monitor records `ff03ffffff00ef00` at 11,560 µs. |
| SlowSender | The receiver times out at 2,564 µs. The abort reaches the monitor at 2,840 µs. Three data identifiers appear before the buffered sender reports reason 3 at 5,562 µs. The target never reports reassembly. |
| BroadcastFailure | The failed broadcast yields no captured connection abort. |

The distinction between wire observation and application delivery explains the three late frames. The source drains its receive buffer every 2 ms and can still process the earlier grant while the abort waits. The delayed-frame check compares identifiers and times. It does not validate their payloads. The implementation also maps an unexpected directed sequence to reason 7, which the four cases above do not independently establish.

## Which clock is sampled?

The successful six-frame exchange uses clocks offset by +100 µs at the source and +200 µs at the target. At each transmit confirmation and accepted receive event the MAC samples its optional `timestampClockModule`, defaulting to simulation time. The [checker](../../../examples/automotive/j1939/check_abort.py) compares the event sequences and sample values to within 1 ps. The existing `CanInd.receptionTime` remains in simulation time. Agreement here checks the clock wiring and event choice. Precision at a physical sampling point and a complete time-provider interface remain open.

With the extended release environment loaded, run both checks from the repository root.

```bash
python3 tests/misc/automotive/check_ethernet28.py
python3 examples/automotive/j1939/check_abort.py
```
