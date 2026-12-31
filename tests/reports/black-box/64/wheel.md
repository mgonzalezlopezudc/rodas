# Reordered wheel telemetry at UDP ingress

The [wheel checker](../../../misc/someip/check_reordered.py) delivers three protected notifications to one production WheelSpeed subscriber through a time-sensitive Ethernet switch. For the middle notification, the switch holds the offset-0 segment for 2 ms and the offset-1,392 segment for 1 ms. The subscriber's receive-only Ethernet capture must contain all nine port-30502 IPv4 UDP telemetry datagrams with their expected bytes in the following order.

| Sample ID | Offsets in arrival order (bytes) | Handoff time (ms) |
| ---: | --- | ---: |
| 1 | 0, 1,392, 2,784 | 25.37802 |
| 2 | 2,784, 1,392, 0 | 37.23466 |
| 3 | 0, 1,392, 2,784 | 45.37802 |

At each third arrival the checker requires a single [`traceTpHandoff`](../../../../src/rodas/applications/someip/WheelSpeed.ned) entry matching the full 3,028-byte restored notification. That includes the Length, notification type with the transport flag cleared, Return Code and all 3,012 protected payload bytes. The sample vector must register the corresponding ID at the handoff time. The handoff and final capture timestamps must differ by less than 1 ns. The observation runs through 50 ms.

[AUTOSAR FO R22-11, document 696](../../../../doc/project/evidence/standard/autosar/someip-r22-11/sources.csv), §4.2.1.4, p. 55, requires complete and correct application delivery within the configured size (PRS_SOMEIP_00744), clearing the transport flag (00746) and receiving ascending and descending offsets (00747). The evidence covers monotone arrival orders with payloads exactly at the subscriber's configured capacity of 3,012 bytes. It uses fixed Profile 04 vectors and assumes the handoff trace reports each invocation faithfully. The capacity sweep remains in [Review 63](../63/README.md#what-reached-the-receivers).

The checker passed on extended INET in release and debug at the same handoff times. With the switch delays forced to zero in a separate release run, it failed at the ingress comparison.

```bash
export TMPDIR="$PWD/out"
source setenv
python3 tests/misc/someip/check_reordered.py --mode release
python3 tests/misc/someip/check_reordered.py --mode debug
```
