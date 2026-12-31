# CAN transmitter delay compensation

`CanPhy.transceiverLoopDelay` models the time from the transmitter's output to its own input. For FD with BRS and XL with error signalling, a nonzero delay enables data-phase bit monitoring at the normal sample point. `enableTransmitterDelayCompensation` switches that monitoring to the secondary sample point (SSP). The local feedback is a delayed copy of the transmitted waveform.

The model measures the loop delay from the returning res or resXL edge in minimum data time quanta, using prescaler one. The SSP is that measured delay plus `fdSspOffset` or `xlSspOffset` in minimum quanta. The default of −1 uses the normal data sample offset. As specified in ISO 11898-1:2024 Clauses 7.3.4 and 6.6.21.3.1, the transmitter detects an SSP mismatch at the next normal sample. It uses nominal timing for the error flag. An SSP that falls in the following arbitration phase is skipped.

To disturb one local feedback sample, enable compensation and set
`fdFeedbackFaultBit` to an encoded bit index counted from SOF at zero.
On every switched FD attempt the monitored value is inverted only if the
indexed data-phase bit has an eligible SSP. The transmitted bits are
unchanged. The default −1 disables this injection.

The [CRC feedback fixture](Iso11898FdCrcFeedback.test) moves the last
CRC bit’s SSP across the first delimiter sample. At equality the SSP
still compares feedback and the next primary sample is in the ACK slot.
The model stops comparing after the delimiter sample. The standard also
allows an optional continuation for local error detection.

| Setup | Normal offset | SSP with compensation | Result in the [protocol test](Iso11898TransmitterDelayCompensation.test) |
| --- | ---: | ---: | --- |
| FD at 2 Mbit/s with 625 ns loop delay | 375 ns | 1,000 ns | Without compensation the transmitter aborts. With compensation it samples the delayed bit and completes. |
| XL at 10 Mbit/s with 187.5 ns loop delay | 75 ns | 262.5 ns | Without compensation the transmitter aborts. With compensation it samples the delayed bit and completes. |
| XL at 10 Mbit/s with 187.5 ns loop delay and 20-quanta offset | 75 ns | 312.5 ns | The transmitter samples past the intended delayed bit and aborts. |

The fixture checks the error flag timing at 34.5 µs after FD SOF, 36.3 µs after uncompensated XL SOF and 36.5 µs after XL SOF with the late SSP. FD with BRS clear completes. XL with error signalling disabled completes with timed ACK even when a transmitter-local bit fault is injected. The model requires exact frame timing for this monitoring and sample-aligned BRS for switched FD frames. [Simultaneous transmitters](can-co-winner-transmitter-delay.md) use separate local loop delays and can report different outcomes for the common frame.

The observer records the error type together with the detector identity. A notification of a peer's error cannot satisfy the local transmitter check. The indication alone does not establish which sampling instant produced that decision.

The three XL boundary cases enable [controller monitoring](can-controller-monitoring.md). For DH2 at index 19, the PHY drives recessive and samples dominant. An SSP at 36.36875 µs leads to a reaction at 36.375 µs. An SSP exactly at 36.375 µs or later at 36.4125 µs moves the reaction to 36.475 µs. The flag begins at the following bit boundary in each case.
