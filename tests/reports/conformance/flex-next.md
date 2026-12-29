# FlexRay coldstart quiet-timer boundary

[The fixture](../../protocol/flexray/FlexRayTtdColdstartQuietRestartBoundary.test) tests the two possible outcomes when a short pulse interrupts coldstart listening on channel A. FlexRay Protocol Specification v3.0.1 (October 2010), §7.2.4.6, Figure 7-14, cancels `tStartup` when the channel goes active and restarts it when idle is recognized. `tStartupNoise` keeps its deadline when the activity produces neither a correctly decoded frame header nor a CAS. At the noise deadline, Figure 7-15 permits a coldstart on a single attached channel if that channel is idle. Channel A is the only attached channel in this test.

The 5 ms cycle has 200,000 microticks of 25 ns. With the configured 121-microtick rate correction limit, Appendix B.4.24, Constraint 37, gives `pdListenTimeout = 2 × (200000 + 121) = 400242` microticks, or 10,006.050 µs. A `RUN` at 3 µs gives an uninterrupted quiet deadline of 10,009.050 µs. The configured noise multiplier of two gives a noise deadline of 20,015.100 µs. The model recognizes idle after a full 11-bit high interval at the receiver (§3.2.5 and Appendix A.1). At 10 Mbit/s this adds 1.100 µs to the end of the 1 µs pulse. The receive-side signal assertion verifies this timing in both runs. The sender starts the pulse a further 0.125 µs before arrival to allow for trunk propagation.

| Run | Pulse arrival (µs) | Idle recognition (µs) | Restarted quiet deadline (µs) | Required collision-resolution entry (µs) |
| --- | ---: | ---: | ---: | ---: |
| 0 | 10,006.925 | 10,009.025 | 20,015.075 | 20,015.075 |
| 1 | 10,006.975 | 10,009.075 | 20,015.125 | 20,015.100 |

The receiver records the incoming pulse and signals idle at the specified time. The test watches the controller from the start for exactly one collision-resolution transition at the earlier of the two timers. It also checks the outgoing channel-A CAS signal and the complete outgoing low history through 21.1 ms. The latter is a model regression: the model starts the 4.1 µs low at entry, while PS10 Figure 5-13 describes a separate MAC CAS action point. The 4.1 µs duration is 11 configured TSS bits plus the 30-bit CAS low (§3.2.1.2.1 and Appendix A.1). This passive-bus scenario covers one nominal-clock receiver, one undecodable low stimulus, and one channel. It makes no claim about simultaneous notifications, electrical behavior, or subsequent cluster integration.

Both runs passed with `MODE=release tests/run-test tests/protocol/flexray/FlexRayTtdColdstartQuietRestartBoundary.test` in the existing RODAS and INET environment.
