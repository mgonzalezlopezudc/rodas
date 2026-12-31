# Review 65 · CAN remote arbitration and fault handling

The [new fixture](../../../protocol/can/Iso11898RemoteArbitration.test)
covers the transition from arbitration loser to receiver with only two nodes
on the bus. At 1 ms both send Classical base-format frames with identifier
`0x555`. Their encoded bids first differ at wire bit 12, where the data
frame drives dominant and the remote frame drives recessive. At 500 kbit/s,
the requester reports loss at 1.024 ms, 24 µs after the bids. It contributes the
acknowledgement and receives the data frame. The requester then wins a new
arbitration with its remote frame, and the data producer acknowledges and
receives it. Each MAC emits one confirmation and no transmit-error-counter
change signal through 3 ms. Matching metadata cannot distinguish an
equivalent replacement from the original pending frame. A contributor
signal identifies the port without measuring the ACK waveform.

All [15 selected fixtures](executions.csv) with the [recorded inputs](dependencies.csv) passed in release and debug, for 25 simulation
runs in each mode.

[ISO 11898-1:2024, edition 3](../../../../doc/project/evidence/standard/iso/11898-1-2024/sources.csv)
§6.6.10.2 (pp. 31–32) specifies RTR polarity and data-frame priority for
matching identifiers and formats. §6.6.17.3–4 (p. 44) requires the losing node
to become a receiver and the losing frame to re-arbitrate. §6.6.10.6
(p. 33) requires a receiver to acknowledge a consistent frame. The evidence
covers one base-format identifier and matched nominal bit rates. The bit
offset is a model notification at the beginning of RTR. The reception
predicates distinguish the frames by RTR, DLC and actual packet data length.

## Related checks

- Arbitration tests cover distinct identifiers and retries, identical
  co-winners with and without a third receiver, bit errors after tied
  arbitration and an XL winner against a Classical contender.
- Confinement checks cover the transmit-counter transition to error-passive,
  error-counting exceptions by wire-bit polarity and the extra
  error-passive transmit delay. The relevant clauses are §8.1.4.2–3
  (pp. 69–70) and §6.6.7.4 (p. 29).
- Bus-off recovery is exercised with idle intervals and under saturated
  traffic. §8.1.4.4 (p. 70) permits recovery after restart and 128 idle
  occurrences. §6.6.7.5 (pp. 29–30) defines the detection of consecutive
  recessive bits. The fixtures verify the model's reported idle
  occurrences, including analytically represented idle periods.
- Receiver checks exercise independent clocks, switched-rate samples,
  ACK delimiter and EOF faults, and controller decisions under controlled
  changes to local observations. The standard specifies frame validity
  in §6.6.15.2–3 (p. 43), error detection and signalling in
  §6.6.21.2–3 (pp. 45–48) and bit timing in §7.3.2 (p. 51).

## Reproduction

From RODAS `0e1b8f95` with the added fixture, select the prepared extended
INET tree `39544ff9c850f9cfde76c44488a152466a370540`. Build both modes,
then run from the repository root in Bash.

```bash
set -e
mkdir -p out
export TMPDIR="$PWD/out"
source setenv
export OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials'
for mode in release debug; do
    MODE="$mode" tests/run-test tests/protocol/can/Iso11898{Arbitration,ArbitrationNoAck,ArbitrationTie,XlSwitchArbitration,RemoteArbitration,ErrorConfinement,CounterPolarity,BusOffRecovery,SaturatedBusOffRecovery,SuspendAndExceptions,ControllerDecisions,DataPhaseSampling,FaultInjection,ReceiverClocks,ReceiverTrailerSampling}.test
done
```
