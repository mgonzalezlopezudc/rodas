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

## Which decisions change the bus outcome?

[Controller decisions](Iso11898ControllerDecisions.test) runs eight isolated links twice. Run 0 uses the ordinary controller inputs. In run 1 a test PHY changes one local input per link or withholds a flag after the controller requests it. Both runs use the same bus configuration and initial bids. The fixture checks the resulting bus and MAC events.

| Local change in run 1 | Required effect |
| --- | --- |
| A samples dominant on the shared recessive first identifier bit. | A withdraws and receives B's 0x600 frame. In run 0 B withdraws and receives A's 0x500 frame. |
| B sees its own recessive level during a collision. | Neither controller reports a local mismatch or drives a flag. The bus still aborts both sends because their wire images differ. Each MAC drops both one-shot frames without confirming either. Both the Classical CAN payload and CAN FD BRS collisions exercise this case. |
| B detects each collision, but the test PHY withholds its flag. | B still reports the request. The 12 µs dominant interval disappears. |
| B measures 625 ns of round-trip delay instead of 1 µs. | At the local propagation limit B accepts the frame and A confirms transmission. |
| B measures a 4 Mbit/s data rate matching its own setting. | B accepts the frame despite the unchanged 2 Mbit/s transmitter configuration. |
| B substitutes a valid preface CRC for the altered service data unit type (SDT). | At 40.275 µs B and a peer have the same damaged input. Only B's local copy is repaired. At 40.300 µs B sees a foreign error and the peer remains a detector. |
| The slipping receiver detects the stuff error but withholds its flag. | The receiver still reports its request while the bus records zero dominant time. |

The matched link keeps the same third node as the echo link. When both bids have identical wire images, that peer must acknowledge and receive one intact frame. Each transmitter must confirm its own packet tree. With differing images, each transmitter must abort and drop its own tree on both the echo and collision links.

These deliberately inconsistent local inputs test the dependency on controller decisions. The medium still schedules the error phase even when the flag is withheld. The fixture does not establish independent physical clocks or full receiver decoding.

## When error counters change

[Counter polarity](Iso11898CounterPolarity.test) changes a stuffed wire bit on a single-bidder link. Under ISO 11898-1:2024, 8.1.4.2 c), exception 2, the transmitter avoids the usual increment of eight when a recessive stuff bit becomes dominant during arbitration. The opposite polarity and a recessive stuff bit after arbitration both cost eight.

The receiver increments its counter by one at detection. It adds eight if it samples dominant on the first bit following its flag. At 500 kbit/s, six flag bits take 12 µs. A second flag extending dominance by 1.4 µs covers a sample at 1.375 µs but ends before a sample at 1.5 µs. The test requires the counter to reach nine only in the first case. A 1.6 µs extension covers the later sample too.

## Error probability and delivery

The [BER fixture](Iso11898FaultInjection.test) tests the independent bit-error model with nominal-phase bit error rate (BER) zero. For data-phase BER p and n data bits including fixed stuff, the expected probability of a faulty frame is 1 − (1 − p)ⁿ.

| Payload in bytes | 512 | 1024 | 1536 | 2048 |
| --- | ---: | ---: | ---: | ---: |
| Data bits | 4631 | 9137 | 13642 | 18148 |

Two seeds each exercise 160 one-shot frames per length at each of 0.00003 and 0.0001 BER. Each cell checks the number of faults within four binomial standard deviations. Packet tree IDs must partition the transmitted frames into clean and corrupt bids. The delivered set must equal the clean set, so a dropped clean frame cannot cancel out a delivered corrupt one. An isolated PHY probe adds 10,000 trials per combination of five lengths and five rates, including zero. These finite checks constrain the model at the tested points.

The [held-out sweep](Iso11898XlBerSweep.test) interleaves all 2,048 payload lengths on a single XL link. BER 0.000073 uses seeds 101 and 103, while 0.000191 uses 107 and 109. The bus uses an independent copy of the sender’s random stream. It computes the probability from the observed length, checks every decision and consumes the bit-position draw on a fault. This check depends on the draw order. For each run, the expected count sums individual fault probabilities and the variance sums pᵢ(1 − pᵢ) over the frames. Four standard deviations bound each consecutive group of 256 lengths and the whole run. Deliveries must match the clean bids by tree and length.

After each sweep the same sender makes 32,768 decisions for each combination of four lengths and nine rates. One rate is fixed at 0.00002. Eight come from separate intervals between 0.00002 and 0.00018. The fixture checks the fault count and the sum of products of consecutive deviations from the expected probability. Copying each even decision to the next trial can preserve the total while making that sum too large. These checks cover adjacent trials at the sampled settings. They cannot establish independence at longer intervals.
