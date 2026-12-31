# Review 53 · Delayed replicas and clock recovery

**The smallest tested history that suppressed every observed duplicate
was two entries at 12 ms and three at 22 ms.** The [experiment](history.py)
keeps both paths up and sets the second path delay at 20 ms. Wheel
messages begin at 25 ms and recur every 10 ms. The two tagged inputs
and the client link are captured separately. Each [sequence](history.csv)
uses the application counter from bytes 16–19 of the UDP payload.

| Configured delay | Primary and secondary copies observed | Client counts at history 1, 2, 3, 32 |
| --- | --- | --- |
| 12 ms | 13 and 12 | 25, 13, 13, 13 |
| 22 ms | 13 and 11 | 24, 24, 13, 13 |

At 22 ms, the first delayed message arrives after counters 2 and 3.
With only two retained entries the output begins 1, 2, 3, 1. The
shorter secondary trace reflects the capture window. The configured
32-entry history delivers 1 through 13 once each. These runs bound
this INET merger under one periodic workload. They do not establish the
IEEE 802.1CB-2017 §7.4.3 recovery algorithm or a general sizing formula.
The next control must separate application counter, payload and stream
sequence through a reset and sequence wrap.

The [clock recovery checker](../../../../examples/automotive/backbone/check_clock_recovery.py)
also passed both missing Follow_Up cases, with distinct later selection
times. Announce, tie, expiration and failover checks passed in release.
Their observation boundary is the simulated clock and port state.
A combined holdover and path-delay experiment remains open.

Run `python3 tests/reports/black-box/53/history.py` after activating the
[review environment](../45/README.md#reproduction). The separate
[redundancy fixture](../../../misc/automotive/check_redundancy.py) passed
in release and debug.
