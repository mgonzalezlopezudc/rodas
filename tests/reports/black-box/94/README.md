# Review 94 · CAN arbitration at local sample points

In two simultaneous Classical base contests, the higher identifier
lost at its own sample point. Swapping the identifiers between the ports
moved the loss from 23.625 µs to 23.5 µs after start of frame (SOF).
A separate experiment outside the propagation budget showed that a
one-nanosecond shift of the remote edge can change which node reports loss.

The [fixture](../../../protocol/can/Iso11898LocalArbitration.test) enables
`enableLocalArbitration` and `enableControllerMonitoring` with a zero
arbitration window. The [earlier propagation check](../90/README.md)
covers the default decision at bid resolution. In the opt-in mode each
PHY reports its driven and sampled levels at its own simulation time.
The losing MAC reports loss at that sample. The surviving MAC reports
a win after both samples of the deciding bit.

## Two links within the propagation budget

[ISO 11898-1:2024](../../../../doc/project/evidence/standard/iso/11898-1-2024/sources.csv)
§§6.6.17.4–5 (p. 44) assign priority to the lower identifier and require
a transmitter driving recessive to withdraw and receive when it monitors
dominant. Section 7.3.2 (pp. 53–55) places the sample at the end of
Phase_Seg1. With zero internal delay, the propagation segment must
cover the round trip. Both links fit within the configured five quanta
(625 ns).

The identifiers `0x554` and `0x555` first differ at wire index 11,
counting SOF as zero. Neither prefix needs a stuff bit before that
difference. At 500 kbit/s the deciding bit starts at 22 µs. The early
and late ports sample 12 and 13 quanta into each 16-quantum bit.
The guards check the number of samples and each port's driven level,
monitored level and time from SOF through the decision.

| Separation | Early port | Late port | Loss after SOF | Winning frame received by loser |
| --- | --- | --- | --- | --- |
| 10 m | `0x554` | `0x555` | 23.625 µs | 106.050 µs |
| 50 m | `0x555` | `0x554` | 23.500 µs | 106.250 µs |

For the winning frame carrying byte `0xa5`, the ACK slot starts at
90 µs. The losing port contributes at the transmitter's ACK sample
and receives the winning identifier after the penultimate end-of-frame
bit plus one-way propagation. The loser attempts transmission again
at 114 µs. Each MAC confirms once. These checks count confirmations
without matching packet trees.

## Propagation boundary

On both long links the early port carries `0x554`. Both transmitters
drive recessive immediately after dominant SOF. At 300 m, the remote
transition arrives exactly at the early port's first identifier sample
and the model reads the new level. The late port loses at bit 11.
At 300.2 m, that transition arrives 1 ns after the early sample.
The early port still sees dominant and loses at 3.5 µs. The late port
sees recessive and wins at 3.625 µs. This reversal distinguishes a
sample of propagated drive from priority alone.

Both long links violate the round-trip limit. Their verdict covers
the model's arbitration response through 25 µs after SOF and makes
no claim about successful frame transfer or recovery. The mode assumes
simultaneous Classical base contenders at the bus nominal rate, fixed
sample phases and one-way delays below one bit. It does not model
resynchronization between contenders. Receiver budget checks and
frame validation run after arbitration.

## Verification

Extended INET at `413f502e0d` passed one verified run per mode.
The fixture SHA-256 was
`541975e3e8f20ae25abbdf2cb3b1c842916b23377ea766c2a7e3dbb4ae6e62e0`.
Changing only the 300.2 m distance to 300 m in the generated release
configuration caused the early port to report a third sample. The
guard allowing two samples rejected the run.

```bash
export TMPDIR="$PWD/out"
source setenv
export OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials'
MODE=release tests/run-test tests/protocol/can/Iso11898LocalArbitration.test
MODE=debug tests/run-test tests/protocol/can/Iso11898LocalArbitration.test
```

The [execution ledger](executions.csv) records both runs. The
[input manifest](dependencies.csv) identifies the tested sources.
