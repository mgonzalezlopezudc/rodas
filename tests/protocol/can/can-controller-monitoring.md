# What a CAN controller observes

Set `CanBus.enableControllerMonitoring = true` on a bus whose ports lead directly to `CanPhy` modules. The default is off. The option makes local comparisons and flag requests part of the bus decision. The medium still schedules the shared waveform. A controller signal establishes the action in the table below. It cannot establish electrical pin timing.

| Fixture | Controller evidence | What the bus still computes |
| --- | --- | --- |
| [Arbitration](Iso11898Arbitration.test) | Each contender compares its stuffed prefix with the wired AND. A recessive sender seeing dominant withdraws immediately from the comparison. | The bus resolves all comparisons during bid resolution. With delayed loss notification, the MAC hears about the loss at the start of the differing bit. |
| [Tied arbitration](Iso11898ArbitrationTie.test) | Both PHYs compare at the nominal sample point. Only B sees a mismatch and requests an active flag at the next boundary. | The bus locates the first difference between co-winners. Data-rate collisions still use central comparison. |
| [Timing violations](Iso11898BitTimingViolations.test) | B computes a 375 ns excess over its propagation budget. D finds its data rate exceeds the sender's by 2 Mbit/s. Each drives an active flag. | These are analytical checks at bid resolution. No sampled offending bit exists in this path. |
| [Fault injection](Iso11898FaultInjection.test) | The receiver recomputes the preface CRC (PCRC) from the submitted wire prefix at the sample after PCRC(0), 40.275 µs after start of frame. | The bus predicts the mismatch, schedules the comparison and starts the flag phase 25 ns later. The receiver uses the same validator. This checks attribution and timing for that wire image. |
| [Nominal sampling](Iso11898NominalSampling.test) | The receiver requests an active stuff-error flag via a direct PHY call. This precedes the error indication and determines whether the bus drives dominant. | The bus computes the sampled levels and the interval for the six flag bits. A gate observer sees no separate error-frame message from the receiver. |
| [Transmitter delay](can-transmitter-delay-compensation.md) | The transmitting PHY compares the two levels at the secondary sample point. The following ordinary sample triggers the pending error. | The model predicts the first discrepancy from the delayed local waveform when preparing the bid. Only a winning transmitter gets these events. The timed path covers reactions within the data phase. |

The three comparison signals `canArbitrationSample`, `canCollisionSample` and `canSecondarySample` encode `4 × bit index + 2 × driven level + sampled level`. Start of frame has index zero. For example, 54 means that at bit 13 the transmitter drove recessive (1) and sampled dominant (0). The arbitration fixture checks the entire ordered sequence, including both stuff bits before this loss.

## Error probability and delivery

The [BER fixture](Iso11898FaultInjection.test) tests the independent bit-error model with nominal-phase bit error rate (BER) zero. For data-phase BER p and n data bits including fixed stuff, the expected probability of a faulty frame is 1 − (1 − p)ⁿ.

| Payload in bytes | 512 | 1024 | 1536 | 2048 |
| --- | ---: | ---: | ---: | ---: |
| Data bits | 4631 | 9137 | 13642 | 18148 |

Two seeds each exercise 160 one-shot frames per length at each of 0.00003 and 0.0001 BER. Each cell checks the number of faults within four binomial standard deviations. Packet tree IDs must partition the transmitted frames into clean and corrupt bids. The delivered set must equal the clean set, so a dropped clean frame cannot cancel out a delivered corrupt one. An isolated PHY probe adds 10,000 trials per combination of five lengths and five rates, including zero. These finite checks constrain the model at the tested points.
