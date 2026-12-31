# Review 50 · Clock differences on a shared CAN bus

All 42 fixtures in the [CAN protocol directory](../../../protocol/can)
passed in both builds, including controls for other frame formats.
The [new six-run fixture](../../../protocol/can/Iso11898ReceiverClocks.test)
asks whether moving one clock difference between two listen-only monitors
also moves the missing reception. The active receiver always matches the
sender. All three receive the matched control.

| Base frame | Matched rates | Change on one monitor | Result at the three MACs |
| --- | --- | --- | --- |
| Classical, identifier 0x10, eight zero bytes | 500 kbps | 492 kbps nominal | Only the changed monitor lacks a reception |
| FD, identifier 0x555, eight 0x55 bytes with rate switching | 500 kbps and 2 Mbps | 4 Mbps data | Only the changed monitor lacks a reception |

In each four-millisecond observation window, port 3 is the sole reported
ACK contributor. The sender reports eight bytes once and emits no transmit
error counter change. No sample stream is requested in these runs.
Consequently a rate comparison alone could reproduce these outcomes.
The [nominal](../../../protocol/can/Iso11898NominalSampling.test) and
[data-phase](../../../protocol/can/Iso11898DataPhaseSampling.test) tests
also exercise successful reception at unequal rates with sample probes.
The new claim remains a regression check. The next comparison needs
the same input with the mismatched node active and independent wire
sample times, including retransmissions.

[Execution ledger](../45/executions.csv) · [ISO 11898-1:2024 rows](../../../../doc/project/evidence/standard/iso/11898-1-2024/requirements.csv)
