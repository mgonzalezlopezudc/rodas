# Review 35 · Classical CAN and CAN FD errors

In both builds, 35 protocol fixtures completed 44 configured runs and both
unit fixtures passed. [ISO 11898-1:2024](../../../../doc/project/evidence/standard/iso/11898-1-2024/requirements.csv)
separates detecting an error, signalling it, changing a controller counter and
returning to service. A failed transfer alone cannot distinguish these decisions.

| Observation | Discriminator and limit |
| --- | --- |
| [Corrupted frame](../../../protocol/can/Iso11898FaultInjection.test) | Flipping bit 98 yields a receiver CRC error, active flag and receive error counter of one at 1.204 ms. The ACK contribution is absent. A separate delayed ACK case generates a pulse that misses the transmitter's sample. |
| [Counter polarity](../../../protocol/can/Iso11898CounterPolarity.test) | The exception depends on the polarity and position of the sampled stuff bit. Changing polarity or moving to the later control field adds eight to the transmit error counter. A 1.4 µs dominant extension covers the 1.375 µs sample and misses the 1.5 µs sample. Only the earlier sample raises the receive counter from one to nine. |
| [Two transmitters](../../../protocol/can/Iso11898CoWinnerAckTiming.test) | A third node acknowledges identical submissions. If only one transmitter sees the pulse, the other's active flag can abort both trees. The comparison binds confirmations and aborts to their originating submissions. |
| [Confinement](../../../protocol/can/Iso11898ErrorConfinement.test) | Counter sequences distinguish the passive transition from a later successful FD transfer and decrement. The error state indicator on that frame supplies a separate wire observation. |
| [Restart under load](../../../protocol/can/Iso11898SaturatedBusOffRecovery.test) | Thirty-two increments of eight cross passive at 128 and bus-off at 256. The node stays silent until recovery. The 128th modeled occurrence falls 34 + 127 × 222 = 28,228 µs after restart. Both counters must read zero when active returns. |

The [vehicle register](../../conformance/vehicle.csv) retains the existing
verdicts. The recovery probe counts modeled occurrences on a fixed peer
schedule. It cannot evaluate every physical bit. Next vary the disturbed
receiver independently of the observer, then repeat across base and extended
identifiers with retransmission enabled. Some shared fixtures also run XL
controls. No XL, FD Light or transceiver qualification follows from this pass.

This review reuses the recorded fixture interpretations. See [commands and
outcomes](executions.csv), [dependencies](dependencies.csv), [input hashes](inputs.sha256)
and [reproduction](../34/README.md).
