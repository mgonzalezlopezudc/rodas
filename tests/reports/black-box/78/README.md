# Review 78 · CAN arbitration at frame-format and identifier boundaries

The [arbitration fixture](../../../protocol/can/Iso11898ArbitrationBoundaries.test)
extends [Review 74](../74/README.md) with five two-node contests on
independent buses. Each pair starts simultaneously at 500 kbit/s with
matched nominal rates and controller monitoring enabled. Both nodes are
XL-capable and the FD frame has bit-rate switching disabled. In every
contest the expected loser submits from port 0 and the expected winner
from port 1.

The [ISO 11898-1:2024 source record](../../../../doc/project/evidence/standard/iso/11898-1-2024/sources.csv)
identifies the third edition. The local original had SHA-256
`0f6446925b6397f968c23c5c38f4a188c4c5e845fac8cb2979f145240ff84ecc`.
Sections 6.6.10.2–3 and 6.6.11.2 specify the field layouts and levels
on printed pages 30–34. Sections 6.6.17.3–5 on page 44 establish
withdrawal, priority and re-arbitration. Section 6.5.2 on page 21
makes re-arbitration conditional on the request remaining pending.
Section 6.6.14 on page 43 requires a receiver to acknowledge a
consistent data or remote frame. The fixture issues no abort or
automatic remote reply.

| Start | First wire difference | Dominant contender | Recessive contender | Expected MAC loss |
| --- | --- | --- | --- | --- |
| 1 ms | 14, Classical r0 versus FD FDF | CBFF data, `0x555` | FBFF data, `0x555` | 1.028 ms |
| 2 ms | 12, base RTR versus extended SRR | CBFF data, `0x555` | CEFF data, `0x15555555` | 2.024 ms |
| 3 ms | 13, IDE after recessive RTR and SRR tie | CBFF remote, `0x555` | CEFF data, `0x15555555` | 3.026 ms |
| 4 ms | 31, last identifier bit | CEFF data, `0x15555554` | CEFF data, `0x15555555` | 4.062 ms |
| 5 ms | 32, extended RTR | CEFF data, `0x15555555` | CEFF remote, `0x15555555` | 5.064 ms |

SOF is wire index 0. The eleven base identifier bits occupy indices
1 through 11. The extended identifier suffix occupies indices 14
through 31. There are no stuff bits through the listed differences.
At bid resolution the bus observer compares the submitted wire images.
At the deciding index the winning PHY reports dominant driven and
monitored, and the losing PHY reports recessive driven and dominant
monitored. Each loss notification is checked at SOF plus the deciding
wire index times the 2 μs nominal bit period.

On each link the losing node acknowledges and receives the winning
packet tree before bidding again. The second bid, the peer's receipt
and the losing MAC's confirmation identify the original losing packet
tree. Reception checks the frame format, identifier, RTR, BRS, DLC and
payload. The guards run through 6 ms and require the expected counts
of bids, attempts, starters, ACK contributions, deliveries and
confirmations, with no error interval reports or error-counter change
signals. The checks exercise the central digital arbitration model.
Independent local sampling under propagation and clock variation
requires separate evidence.

## Verification

The fixture SHA-256 is
`d888b52da015ac0a476e7c9a8c57ccbbdafa68ee9d5accd7e998b500062ff4e2`.
The fixture passed with one verified run each in release and debug using
`tests/run-test` with the extended INET build based on `413f502e0db5`.
The RODAS library SHA-256 values are
`19eee2221bfd68f09b17f4a0026294562663eeaf90700ea184f699ef6d196924`
in release and
`7656fa5e2399308e2ccab5c2e5a1deb86669ab18fb68549e4ade9274287a6b5a`
in debug.

The [execution ledger](executions.csv) records both commands and their [input hashes](dependencies.csv).
