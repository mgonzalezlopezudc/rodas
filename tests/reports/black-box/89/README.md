# Review 89 · CAN FD feedback at the CRC delimiter

The [FBFF fixture](../../../protocol/can/Iso11898FdCrcFeedback.test)
places a disturbance in the transmitter's feedback for the final CRC
sequence bit. Three independent links move the secondary sample point
(SSP) by one data quantum on either side of the first CRC delimiter sample.
A fourth link uses the coincident timing with the disturbance disabled.
This exercises the data-phase boundary left open in [Review 79](../79/README.md).

## Timing

ISO 11898-1:2024 §7.3.4 and Figure 35 put the end of FD transmitter
delay compensation (TDC) at the first CRC delimiter sample, which
still belongs to the data phase. The figure illustrates a local
disturbance with an SSP after the boundary. Figure 36 permits a
controller to continue that check into the following arbitration
phase. RODAS stops at the delimiter sample. For an eligible discrepancy,
§6.6.21.3.1 and Figure 30 put detection at the following primary sample
and the start of the error flag after nominal Phase_Seg2. These appear
on printed pages 47–48 and 56–58 of the third edition PDF.
[ISO 11898-1:2024 source record](../../../../doc/project/evidence/standard/iso/11898-1-2024/sources.csv)

All four transmitters send identifier `0x123` with bit rate switching
(BRS) and one payload byte `0x20`. The observer checks all 57 bits in
each submitted bid, from SOF at index zero to the recessive final
CRC-17 bit at index 56. The disturbance makes the local feedback for
that bit dominant. The test uses the same bid prefix as the
[FBFF frame vector](../../../unit/CanFrameVectors_1.test).

The nominal bit time is 2 µs and the data bit time is 500 ns. At a
75% sample point, the BRS sample is 33.5 µs after SOF and its 125 ns
data Phase_Seg2 ends at 33.625 µs. After 39 data bits, the final CRC
sequence bit starts at 53.125 µs. The next bit is the CRC delimiter
and its 375 ns data sample lies at 54 µs. The first ACK sample follows
one nominal bit later, at 56 µs. The SSP offset from the transmitted
CRC bit start is the loop delay plus 12 data quanta (375 ns).

| Link | Loop delay | Final CRC SSP after SOF | Required reaction | Dominant interval starts after SOF |
| --- | ---: | ---: | --- | ---: |
| Before | 468.75 ns | 53.96875 µs | Bit 57 at 54 µs | 54.5 µs |
| Coincident | 500 ns | 54 µs | Bit 58 at 56 µs | 56.5 µs |
| After | 531.25 ns | 54.03125 µs implied by the offset | None | None |
| Clean | 500 ns | 54 µs with matching feedback | None | None |

The fixture requires one reported comparison with the expected levels
and one reported primary-sample reaction on each failing link. It
requires the detecting sender to receive an active bit-error indication,
increase its transmit error counter to eight and abort and drop the
submitted packet tree at the start of a 12 µs dominant interval.
The receiver MAC sees no delivery through the 9 ms observation guard.
On the after and clean links the sender confirms the submitted tree and
the receiver MAC sees one delivery. These links must complete the guard
without a mismatch comparison, reaction, sender error indication or
dominant error interval.

The coincident case checks the model's ordering at one simulator
timestamp. Its precise reaction one nominal bit later is a regression
expectation. Suppression after the delimiter sample also checks the
model's selected behavior under Figure 35.

## Scope

The model computes feedback from a configured loop delay. The fixture
checks its reported offset, discrepancies and outcomes. It leaves
per-frame measurement of the FDF-to-res edge and the optional extended
SSP sequence in Figure 36 open. The dominant interval is a bus-level
observation. It does not identify individual contributions to the flag.

## Verification

The fixture SHA-256 is
`925f080f4f04fd3fd35d735e1d57b407d9673cb1c51f6beeb22f05049f871c85`.
Release and debug each passed one verified run with the extended INET build.

As a negative control, changing only the expected late offset in a generated
release probe from 906250 to 906251 ps failed the filtered sample-offset
guard at 9 ms. The unfiltered event count alone would have passed.

The earlier monitor retained a discrepancy only when the reaction index
lay inside the encoded bid. A reaction at the delimiter or the following
ACK slot could therefore schedule a bus error without emitting the
comparison and reaction signals. The monitor now records both indices.
The optional feedback fault changes the local observation only.

The [execution ledger](executions.csv) and [input manifest](dependencies.csv)
include the new fixture and a replay after the PHY change. The replay
covers 17 existing CAN and ISO-TP fixtures in release and five CAN
fixtures in debug, including [Review 84](../84/README.md).
