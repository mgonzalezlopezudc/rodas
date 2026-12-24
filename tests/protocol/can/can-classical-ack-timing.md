# Classical CAN ACK timing

`CanBus.enableAckTiming` enables receiver-clock ACK timing for Classical CAN frames with one transmitter. It uses exact frame timing and each PHY's nominal bit timing. After a successful CRC and CRC delimiter check, the receiver drives ACK for one local bit. The bus applies the configured cable delay in both directions. The transmitter accepts ACK if an eligible receiver's dominant pulse covers its nominal sample point. If it samples recessive, the existing ACK error path starts the error flag at the next bit.

The [protocol test](Iso11898ClassicalAckTiming.test) uses 500 kbit/s, sixteen time quanta per bit and a propagation speed of 200 million meters per second. The transmitter samples at 75% of the 2 µs ACK bit, or 1,500 ns after the slot starts.

| Link | Round-trip delay | Expected result |
| --- | ---: | --- |
| 149 m, timed ACK | 1,490 ns | The sample is dominant. The receiver gets the frame and the transmitter completes successfully. |
| 151 m, timed ACK | 1,510 ns | The sample is recessive. At the end of the slot, the transmitter's TEC rises by eight and the frame is discarded. |
| 151 m, aggregate ACK | 1,510 ns | The eligible receiver supplies aggregate ACK and the frame completes. |

The test leaves the independent analytical propagation budget check off. [CAN FD ACK timing](can-fd-ack-timing.md) and [CAN XL ACK timing](can-xl-ack-timing.md) use the same flag with their format-specific rules. [Simultaneous transmitters](can-co-winner-ack-timing.md) each sample ACK on their own nominal clock. [Receiver trailer sampling](can-receiver-trailer-sampling.md) additionally checks the delimiter and EOF at each receiver.

## When the receiver rejects the CRC

With timed ACK and error signalling enabled, a failed final frame check suppresses the receiver's ACK pulse. The sender still samples the slot. On the [Classical CAN link](Iso11898FaultInjection.test), it samples recessive at 1,201.5 µs and starts its ACK error flag at 1,202 µs. The receiver starts its CRC error flag one bit later, at 1,204 µs. The two active flags occupy seven dominant bits together. The eight recessive delimiter bits end at 1,232 µs.

The FD case samples twice before reporting the missing ACK. The [XL case](Iso11898MalformedFrameAck.test) changes the final format check pattern bit. Both require the receiver flag to start one nominal bit after the sender flag. These observations cover the scheduled bus interval and controller indications. The model validates the supplied wire image centrally.
