# Review 39 · FlexRay TT-D startup and clock correction

The integration checks distinguish a valid second startup identity at 281
ticks from one just outside the limit at 282 ticks. The distinction survives
when the initial reference is supplied only on channel B. In the
[dual-channel run](../../../protocol/flexray/FlexRayTtdLateIntegrationBoundary.test),
copies of identity 1 on A and B count as one identity. In the
[B-only control](../../../protocol/flexray/FlexRayTtdLateIntegrationBoundaryB.test)
identity 2 arrives on A. Eligibility and the transition back to listen
distinguish the two outcomes. Neither test establishes every startup sequence.

## Time and state observations

The [TT-D register](../../../../doc/project/evidence/standard/flexray/protocol-3.0.1/requirements.csv)
relates integration to §§7.2.4.14 and 8.5.3 and clock correction to §§8.6–8.7.
The fixtures fix the following tolerances and observation instants.

| Stimulus | Observation |
| --- | --- |
| [Quiet restart](../../../protocol/flexray/FlexRayTtdColdstartQuietRestartBoundary.test) | Idle at 10,009.025 and 10,009.075 µs leads to collision resolution at 20,015.075 and 20,015.100 µs respectively. |
| [Scripted drift](../../../protocol/flexray/FlexRayScriptedDrift.test) | The oscillator changes from zero to +100 ppm and back. The first five drifting cycle starts agree with the piecewise rate integral within 25 ns. The other oscillator supplies nominal starts. Synchronization is disabled for this control. |
| [Offset distribution](../../../protocol/flexray/FlexRaySyncOffsetBoundary.test) | The controller reports 40 microticks. The macrotick is 4,994 one picosecond before 10,005.5 µs and 4,995 at that instant. Cycle 2 starts at 10,011 µs. |
| [Alternating loss](../../../protocol/flexray/FlexRaySyncRatePairing.test) | Cross-channel samples fail to form a pair. Consecutive same-channel pairs raise the applied rate to four and then eight microticks. After the missing pair only the reported value of eight is checked. |
| [Missing terms](../../../protocol/flexray/FlexRaySyncLoss.test) | Passive entry occurs at 10.010 ms. Reception continues in cycle 2 slot 2 before halt at 20.010 ms. The [recovery scenarios](../../../protocol/flexray/FlexRayNormalPassiveRecovery.test) separately check transmission gating and return to active. |

These observations combine controller, wire and clock probes from separate
scenarios. A combined experiment still needs an independent startup trace,
drift while synchronized, loss and restoration on each channel, and subsequent
transmission times measured against one external clock. The Dynamics target
remains open. Electrical evidence is addressed in [Review 44](../44/README.md).

[Commands and outcomes](executions.csv) · [Dependencies](dependencies.csv) ·
[Input hashes](inputs.sha256) · [Reproduction](../34/README.md)
