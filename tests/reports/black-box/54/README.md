# Review 54 · PC5 selection across 10.24 seconds

A source reports candidates at 10.234 s after competitor traffic at
10.134 s. The [window calculation](window.py) enumerates eligible absolute
slots from two slots after the request through 10.246 s inclusive.
It applies the repeating bitmap 11001 and includes both subchannels.
Each window crosses 10.24 s. The [complete lists](window.csv) agree
after removing just the first pair for priority 1 and none for priority 8.

| Numerology | Competitor priority | Bitmap pairs | Reported | Selected slot and subchannel | Delivery in seconds |
| ---: | ---: | ---: | ---: | --- | ---: |
| 0 | 1 | 14 | 13 | 10236, 1 | 10.237 |
| 0 | 8 | 14 | 14 | 10236, 0 | 10.237 |
| 1 | 1 | 28 | 27 | 20470, 1 | 10.2355 |
| 2 | 1 | 56 | 55 | 40939, 1 | 10.235 |

All selected resources precede the boundary. The lists include later
resources, so this run can detect truncation of the candidate set.
It cannot establish transmission after frame-number rollover. Next
place the first admissible grant after the boundary and supply the
same independent sensing trace to both schedulers.

The [SCI](../../conformance/pc5-29.md) and [resource](../../conformance/pc5-30.md)
checks passed on the restricted configurations. The independent 5G-LENA
query again matched 29 capacity entries with feedback and 29 without.
It does not decode SCI or adjudicate selection. Keep the existing
[feedback differences](../../conformance/pc5-next.md) open.

Use `python3 tests/reports/black-box/54/window.py` with the release adapter.
Build the [reference probe](../../conformance/pc5-27.md) as
`out/r45/native-tbs` for the [ledger command](../45/executions.csv).
This pass reused the [Review 40](../40/README.md) executable.
