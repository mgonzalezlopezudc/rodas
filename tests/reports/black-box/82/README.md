# Review 82 · CAN FD frame validity at the last two EOF bits

A dominant final end-of-frame (EOF) bit left the receiving MAC with one
matching packet and an overload indication. The transmitter reported an
error and withheld confirmation. Moving the fault one bit earlier
prevented delivery. This distinction held for all sixteen data length
codes (DLCs) in both FD formats with bit-rate switching (BRS) requested.

The [fixture](../../../protocol/can/Iso11898FdFrameValidity.test) uses
three independent two-node links per configuration. Each sender has one
request and retransmission disabled. The clean link controls for a bad
frame configuration. The other links inject a dominant bit in the first
attempt. Receiver trailer sampling is enabled on all three buses.

| Observable through 3 ms | Clean | Penultimate EOF | Final EOF |
| --- | ---: | ---: | ---: |
| Receiver ACK contributions | 1 | 1 | 1 |
| Matching packets at receiving MAC | 1 | 0 | 1 |
| Receiver overload reports | 0 | 0 | 1 |
| Sender confirmations | 1 | 0 | 0 |
| Sender error counter changes to 8 | 0 | 1 | 1 |

[ISO 11898-1:2024](../../../../doc/project/evidence/standard/iso/11898-1-2024/sources.csv)
§6.6.15.2 places the receiver validity boundary one bit before the
transmitter boundary when error signalling is enabled. ACK alone cannot
establish either outcome. The bus reports the calculated fault position
for port 1, while packet and confirmation counts distinguish the outcomes.
Table 5 and §6.6.11.3 supply the DLC mapping. Codes 0–8 give their own
byte count and codes 9–15 give 12, 16, 20, 24, 32, 48 and 64 bytes.
The packet check covers identifier, format, data frame, bit-rate switching,
DLC, length and every fill byte.

The checks observe digital MAC outcomes on one-shot links. They leave
automatic retries, LLC delivery, actual bit rates, error and overload flag
timing, physical sample timing, unswitched FD
and transitions to error passive for separate experiments.

## Reproduction

Use the [commands](executions.csv) with the extended INET build and
[recorded inputs](dependencies.csv). Release and debug each passed 32 configurations
with three links apiece.
