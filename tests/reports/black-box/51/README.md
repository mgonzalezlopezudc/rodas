# Review 51 · ISO-TP sender state between transfers

All 14 [ISO-TP fixtures](../../../protocol/isotp) passed in both builds.
The [new fixture](../../../protocol/isotp/IsoTpWaitRestart.test) repeats
the same 16-byte transfer at 1 and 21 ms on a Classical CAN link. With a
limit of one and then three, the data sender receives exactly the limit
or one extra WAIT frame before Clear To Send (CTS).

| WAIT limit | WAIT count per transfer | Result during 39 ms |
| ---: | ---: | --- |
| 1 | 1 | Two deliveries of sixteen 0xaa bytes |
| 1 | 2 | Two overruns and no delivery |
| 3 | 3 | Two deliveries of sixteen 0xaa bytes |
| 3 | 4 | Two overruns and no delivery |

At the limit each CTS precedes consecutive frame indications 0x21 and
0x22. An excess WAIT precedes an overrun indication within 100 µs, before
the later CTS. Only the two first frames are submitted in those runs.
A constant positive budget of two could pass [Review 38](../38/README.md)
and fails here. An implementation retaining state until the late CTS
could still pass. Next suppress that CTS and vary the second block grant.

These observations characterize sender policy. The complete ISO 15765-2:2024
text is still needed for F025. The separate [CanTp subset](../../../../doc/project/evidence/standard/autosar/cantp-r24-11/requirements.csv)
covers a different decision. Under SWS_CanTp_00283 the tested extended
grant carries the configured target in byte zero. The mixed-address
branch instead requires the address extension. The [grant controls](../../../protocol/isotp/ExtendedFlowStatus.test)
retain their bounded verdict. No ISO WAIT interpretation follows from them.

[Execution ledger](../45/executions.csv)
