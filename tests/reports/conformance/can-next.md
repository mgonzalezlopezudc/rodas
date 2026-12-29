# CAN arbitration and XL bit-rate boundaries

[Iso11898XlSwitchArbitration.test](../../protocol/can/Iso11898XlSwitchArbitration.test) checks arbitration between two frame formats, then follows the winning XL frame through both bit-rate transitions. The reference is ISO 11898-1:2024, third edition, from the local standards corpus.

## Arbitration

Both transmitters start at 1 ms. The XL identifier `0x555` is binary `10101010101` and the Classical base identifier `0x556` is `10101010110`. Their first difference is at identifier bit 1, corresponding to zero-based wire index 10 because start-of-frame precedes the identifier and the shared prefix needs no stuffing. The XL transmitter drives dominant there. Clauses 6.6.17.4 and 6.6.17.5 require the Classical contender to yield and become a receiver. The fixture checks the first differing bid bit, the winning port, the Classical MAC's loss notification 20 µs after start-of-frame, and its receipt of the winning XL frame. A dedicated receiver sees the XL frame followed by the queued Classical frame.

## Switching and fault

Clauses 6.6.12.3, 6.6.12.5 and 6.6.12.6 put the two digital bit-rate transitions between ADH and DH1 and between FCP0 and DAH. At 500 kbit/s the 18 nominal bits through ADH take 36 µs. At 10 Mbit/s the 134 data-phase bits take 13.4 µs. The data-phase count is two DH bits, 117 bits from DL1 through FCRC for one payload byte, 11 fixed stuff bits under Clause 6.6.13.3.2, and four FCP bits. With matched clocks and 75% sample points, the following offsets bracket the transitions.

| Sample | Offset from start-of-frame |
| --- | ---: |
| ADH | 35.500 µs |
| DH1 | 36.075 µs |
| FCP0 | 49.375 µs |
| DAH | 50.900 µs |

The fixture checks every offset through AH2, for 156 samples. On an isolated bus it changes both DH bits from recessive to dominant before the model validates the bid, removing the recessive data interval at the start of the XL data phase. Clause 6.6.12.3 requires a form error for a dominant DH1, while allowing one to six consecutive recessive samples. The receiver reports a form error, and the fixture checks for absence of receiver delivery and sender success confirmation. This fault exercises wire validation. The timing observations cover matched digital clocks with the configured sample point, and the arbitration observations cover the medium's bid-resolution model. Electrical mode changes, propagation-sensitive arbitration and sampled detection of a fault injected after wire validation remain outside this fixture.

## Verification

The fixture passed one release-mode run using `tests/run-test` with the existing simulator libraries.
