# Review 98 · Sampled CAN arbitration at IDE and controller shutdown

Two simultaneous Classical base data frames with identifier 0x008 tied at
IDE. On a separate link, controller shutdown between two sample points
ended the first contest. The controller that had already lost transmitted
its queued frame, then both controllers contended again after restart.
The [fixture](../../../protocol/can/Iso11898LocalArbitrationLifecycle.test)
checks both links in one run and observes them through 3.5 ms.

Each link uses 500 kbps with samples 1.5 and 1.625 µs into the nominal
2 µs bit. The two transmitters are 10 m apart. At the configured
propagation speed their signals take 50 ns to reach one another and
25 ns to reach a third, receiving node at the midpoint.

## Tie through IDE

The unstuffed prefix through IDE contains SOF, identifier
`00000001000`, dominant RTR and dominant IDE. The first run of five
dominant bits inserts a recessive bit at wire index 5. IDE completes
another run of five at index 14. The recessive bit at index 15 is part
of the wire image after the arbitration comparison ends.

The fixture compares all 15 reported samples per controller, with SOF
at index 0 and matching driven and monitored levels at both local
sample points. Both controllers report a win at 1.029625 ms, the later
IDE sample. The midpoint receiver contributes ACK at both transmitters’
ACK samples, 1.0915 and 1.091625 ms. Both senders confirm their respective
application packets, and the midpoint node receives the shared data
frame once at 1.106 ms. RODAS uses its common frame-valid event for this
delivery with two winners.

The bit layout, stuffing rule and IDE endpoint follow §§6.6.10.2,
6.6.13.2 and 6.6.17.4 of
[ISO 11898-1:2024](../../../../doc/project/evidence/standard/iso/11898-1-2024/sources.csv).
The model exposes SOF in its arbitration sample trace and uses the two
chosen sample positions to make the endpoint observable independently
at both controllers.

## Shutdown after a loss

At 1 ms, the earlier sampler sends 0x555 and the later sampler sends
0x554. They first differ at wire index 11. The earlier sampler drives
recessive and observes dominant at 1.0235 ms, and its MAC reports
arbitration loss. At 1.02355 ms, the scenario shuts down the remaining
bidder, 75 ns before that node's scheduled sample. Its recorded samples
end at index 10. The early node bids again at shutdown and confirms the
same application packet. The listener receives that packet at
1.129575 ms. Complete send and delivery counts exclude the withdrawn
packet.

The stopped node restarts at 2 ms. New application requests start a
second 0x555 versus 0x554 contest at 3 ms. Both sample traces reach
index 11, and the first transmitter reports loss at 3.0235 ms. The
restarted transmitter wins at 3.023625 ms. The losing transmitter
receives 0x554 and retries at 3.114 ms. The listener receives both fresh
requests in the order 0x554 then 0x555. The MAC deliveries correlate to
the application packet trees and the bus reports zero error-phase
durations across the observation.

The priority and local comparison follow §§6.6.17.4–5 and 7.3.2 of
[ISO 11898-1:2024](../../../../doc/project/evidence/standard/iso/11898-1-2024/sources.csv).
The shutdown, idle notification and restart are RODAS lifecycle
behavior. The fixture observes controller signals and packet delivery
for one scripted shutdown between adjacent local samples.

## Reproduction

The single run passed in release and debug with OMNeT++ 6.5.0 and
extended INET based on `413f502e0db5d3bb6f1e8c37e8776fc2a9fea551`.
Select the corresponding extended INET build and run from the project
root.

```bash
export TMPDIR="$PWD/out"
source setenv
export OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials'
MODE=release tests/run-test tests/protocol/can/Iso11898LocalArbitrationLifecycle.test
MODE=debug tests/run-test tests/protocol/can/Iso11898LocalArbitrationLifecycle.test
```

The tested fixture's SHA-256 is
`ea1114ea8cadb2b23da67683922ca6b2b54c752ea8bf47d16523d5452a48dcdf`.

The [execution ledger](executions.csv) records both commands and the [input manifest](dependencies.csv) identifies the tested sources.
