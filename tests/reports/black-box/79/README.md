# Review 79 · CAN FD secondary sample timing

The [FBFF fixture](../../../protocol/can/Iso11898FdSecondarySampleBoundary.test)
uses three independent links to move the same transmitter feedback
discrepancy across a primary sample. A fourth link checks successful
transmission with compensation when the primary sample would read a
different level. This addresses the interior fast-phase reaction
boundary identified in [Review 70](../70/README.md) and
[Review 74](../74/README.md).

## Timing oracle

The [ISO 11898-1:2024 source record](../../../../doc/project/evidence/standard/iso/11898-1-2024/sources.csv)
identifies the third edition PDF. The local SHA-256 matches
`0f6446925b6397f968c23c5c38f4a188c4c5e845fac8cb2979f145240ff84ecc`.
Sections 6.6.11.2–3, Figures 18 and 20, supply the FBFF prefix.
Section 7.3.4 on printed pages 56–58 defines the secondary sample
point (SSP) as the loop delay plus a configured offset. A transmitter
using TDC compares the delayed feedback at the SSP and reacts at the
subsequent primary sample. Section 6.6.21.3.1 and Figure 30 on printed
pages 47–48 put the switch to nominal timing at that primary sample.
The active flag starts after nominal Phase_Seg2 and consists of six
dominant nominal bits under §6.6.5.2.

The nominal bit is 2 µs and the data bit is 500 ns. Both primary sample
points are at 75% of their bit times, and the data quantum is 31.25 ns.
The test checks the submitted prefix from SOF through DLC. With ID
`0x555`, active ESI and DLC 8, there is no stuff bit before the DLC
and BRS, ESI and the first DLC bit have indices 16, 17 and 18. BRS is
sampled at 33.5 µs after SOF, followed by 125 ns of data Phase_Seg2.
The dominant ESI therefore starts at 33.625 µs. A configured offset of
17 data quanta (531.25 ns) from the delayed ESI start reads the first
DLC bit, which is recessive.

| Link | Loop delay | ESI SSP after SOF | Following primary sample | Dominant interval starts after SOF |
| --- | ---: | ---: | --- | ---: |
| Before | 312.5 ns | 34.46875 µs | Bit 18 at 34.5 µs | 35.0 µs |
| Coincident | 343.75 ns | 34.5 µs | Bit 19 at 35.0 µs | 35.5 µs |
| After | 375 ns | 34.53125 µs | Bit 19 at 35.0 µs | 35.5 µs |

Each failing link requires exactly one reported dominant-to-recessive
ESI comparison, one reaction at the indexed primary sample and one
12 µs dominant interval beginning 500 ns after that sample. The
sender receives its own bit-error indication, increases TEC to eight
and aborts and drops the submitted packet tree at the start of that interval.
Completion and receiver delivery are absent through the 9 ms guard.

The clean link uses a 625 ns loop delay and a 375 ns configured offset.
The primary ESI sample at 34 µs corresponds to bus time 33.375 µs,
which is within recessive BRS. The SSP at 34.625 µs corresponds to bus
time 34.000 µs, which is within dominant ESI. The test checks the
reported 1 µs offset, absence of the mismatch reaction and active
interval, one receiver delivery and confirmation of the submitted tree.

The coincident case checks the simulator’s ordering of simultaneous events.
The clean-link sample levels follow from the configured timing. The observer
measures neither those levels nor individual contributions to an error flag.

## Scope

The model uses a configured pure loop delay. The fixture checks the
resulting SSP position and reported comparison and error timing.
Measuring the FDF-to-res edge on each frame and selectively disturbing
a late CRC bit to distinguish sampling at the CRC delimiter from
suppression after it remain open. A constant offset that makes feedback
appear one bit late already creates a discrepancy at ESI in this frame.

## Verification

The fixture SHA-256 is
`af42d1c162d6b2f49258ee6171923bd656d47413ab3c03ca75879aa2075b5e86`.
Release and debug each passed one verified run with the extended INET build.

The [execution ledger](executions.csv) records both commands and their [input hashes](dependencies.csv).
