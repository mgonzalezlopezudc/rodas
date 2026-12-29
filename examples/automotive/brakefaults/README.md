# Cooperative braking under in-vehicle network faults

These configurations follow the junction's pedestrian warning from the car's
perception controller through CAN FD, an ACF gateway, Ethernet, a second CAN
bus and the brake actuator. The baseline uses the Kalman policy, authenticated
commands and Profile 5 protection. Compare each fault with `BrakeFaultBaseline`
using the same seed. The source and sink record command serials, authentication
and protection results, and brake application and release; the gateway records
batching and sequence information. The car's motion and pedestrian observations
remain part of the same simulation, so a delayed or rejected command can be
traced through to the physical outcome.

| Configuration | Change from baseline | Interpretation |
| --- | --- | --- |
| `BrakeCanContention` | A CAN node sends higher-priority 0x080 frames from 3 to 4 s. | Actual CAN arbitration and frame service delay; it is not a bus-off fault. |
| `BrakeEthernetOverload` | A second UDP flow shares the first Ethernet uplink from 3 to 4 s. | The switches and queues model contention and drops; the flow is synthetic camera-like traffic. |
| `BrakeBatching` | The talker waits up to 50 ms to close a batch. | Existing ACF gateway batching delays the oldest record; it does not imply a particular production gateway policy. |
| `BrakeClockAhead`, `BrakeClockBehind` | Source command timestamps are offset by +50 or -50 ms. | A fixed clock error affects future-time rejection or remaining validity. This does not model clock synchronization or drift. |
| `BrakeCounterRepeat` | The second command reuses the preceding Profile 5 counter with a fresh valid authentication tag. | Isolates E2E sequence handling from security freshness rejection. Subsequent counters resume normally. |
| `BrakeGatewayRestart` | The primary talker gateway crashes at 3 s and restarts at 3.3 s. | Pending gateway work is lost; subsequent renewable commands can recover the path. |
| `BrakeRedundant`, `BrakeRedundantFailure`, `BrakeSingleFailure` | A second gateway pair carries the same CAN frames over a separate direct Ethernet link; the failure cases crash the primary gateway from 3 to 4 s. | Compare the redundant and single-path failure. Both paths share the source and destination CAN buses, actuator and security receiver, so this is not complete end-to-end redundancy. Duplicate authenticated units can be rejected as replays. |

The extra CAN source is disabled in all other cases. The alternate path adds a
2 ms gateway wait, which makes the duplicate arrive later and helps distinguish
it from the primary copy. All offsets, loads and failure windows are controlled
simulation choices, not measurements of a particular vehicle. A run's result
also depends on whether a warning is actually generated during the selected
window; inspect the recorded events before attributing an outcome to a fault.

Activate the project environment with the extended INET build, then from this
directory run, for example:

```sh
rodas --release -u Cmdenv -c BrakeFaultBaseline --result-dir=../../../out/brakefaults/baseline
rodas --release -u Cmdenv -c BrakeRedundantFailure --result-dir=../../../out/brakefaults/redundant-failure
```

Use a fresh result directory for each run. See the [resilience study](../resilience/)
for the traffic scenario, policy definitions and previously published results;
those results retain their original explicit policy choices.

With the release build and seed 0, the baseline first applied the brake at
3.440428 s. In the corresponding runs, batching moved onset to 3.490428 s,
Ethernet overload to 3.480921 s, and the repeated counter to 3.840430 s.
The repeated unit produced Profile 5 `REPEATED` while authentication accepted
it. With the primary gateway down from 3 to 4 s, the redundant path applied the
brake at 3.442415 s, whereas the single-path comparison applied it at
4.640427 s. The +50 ms source clock offset caused the sink to reject commands
as future-dated in this run. These are individual simulation observations,
not estimates of fleet reliability; the backup result in particular does not
cover common CAN, receiver or power failures.
