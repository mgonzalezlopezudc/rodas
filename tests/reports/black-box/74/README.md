# Review 74 · Extended Classical and FD arbitration

The [extended-format fixture](../../../protocol/can/Iso11898ExtendedFormatArbitration.test)
exercises the same-identifier priority case that [Review 70](../70/README.md)
had traced only to the extended-format comparator. Two FD-capable nodes
submit one-byte data frames at 1 ms with the same 29-bit identifier,
`0x15555555`. The Classical contender uses CEFF and the FD contender
uses FEFF with bit-rate switching disabled. The FD contender is connected
to port 0 and the Classical contender to port 1.

## Arbitration and re-arbitration

The [ISO 11898-1:2024 source record](../../../../doc/project/evidence/standard/iso/11898-1-2024/sources.csv)
identifies the third edition PDF. Its local SHA-256 matches
`0f6446925b6397f968c23c5c38f4a188c4c5e845fac8cb2979f145240ff84ecc`.
Sections 6.6.10.2–3 and 6.6.11.2 give the shared field layout and the
first difference. The reserved Classical bit r1 is dominant at the
position of the recessive FD format bit, FDF. Section 6.6.17.4 requires
a transmitter that sends recessive while monitoring dominant to withdraw
and become a receiver. Section 6.6.17.5 gives CEFF priority over FEFF for
equal identifiers. This fixture exercises arbitration loss. Section 6.6.11.2 also allows a non-XL node to report a bit error at this comparison. Sections 6.5.2 and 6.6.17.3 require re-arbitration
after loss, subject to the LLC user's ability to abort a pending
request. The key passages are on printed pages 21, 30–31, 33–34 and 44.

SOF occupies index 0. The eleven high identifier bits, SRR, IDE, the
eighteen low identifier bits and RTR/RRS occupy indices 1 through 32.
This prefix never reaches a run of five equal bits, so the first
difference is at index 33 with no preceding stuff bit. The fixture
checks both submitted wire images at the first difference and checks
the PHY's reported driven and monitored values for both contenders.
Only the Classical port starts the first frame. The FD MAC loss occurs
66 µs after start-of-frame in this model's bit-timed notification mode.
The bus compares the bits at bid resolution, before that notification.

The FD node then acknowledges the winning frame and its MAC receives
the original Classical packet tree. After delivery, the FD node
submits the same packet tree as its initial bid. The Classical node
acknowledges and receives that FEFF frame, and the FD MAC confirms
the original tree. The 3 ms observation window guards the number of
attempts, starters, ACK contributions, deliveries and confirmations,
and rejects a bus error interval or a change to either error counter.
These observations establish withdrawal and re-arbitration in the
digital contest with matched nominal rates. Measuring each
transceiver's withdrawal instant requires a propagated waveform.

## Remaining Core paths by role

The [requirements catalog](../../../../doc/project/evidence/standard/iso/11898-1-2024/requirements.csv),
[Review 46 role IDs](../46/features.csv) and [Review 70 evidence map](../70/survey.csv)
give the coverage baseline. Each row below identifies an observable
normal path or boundary still needed for a Core verdict, which requires
a recorded check for every applicable mandatory path. Apply optional
features only to profiles that select them.

| Role | Evidence already available | Core paths still to close |
| --- | --- | --- |
| Classical encoder and receiver, F031–F033 and F185 | [Frame vectors](../../../unit/CanFrameVectors_1.test) cover base data and extended remote encoding. [Classical exchange](../../../protocol/can/Iso11898ClassicalCanExchange.test) covers both data widths through the MAC, and [DLC service](../../../protocol/can/Iso11898DlcService.test) checks eight bytes for explicit DLCs 8 through 15 in both formats. | Catalog CBFF and CEFF data and remote paths separately under §§6.4.3 and 6.6.10. Use complete reference vectors for CEFF data and CBFF remote, zero-data boundaries and the bit-level DLC retained across the MAC. Check matching remote replies by format in both the LLC-user and configured automatic-response paths under §6.4.5.2. |
| FD encoder and receiver, F036–F037 and F185 | The vectors cover both identifier widths, the CRC-17/21 boundary and fixed stuffing. [DLC and ESI](../../../protocol/can/Iso11898CanFdDlcAndEsi.test) and [passive transmission](../../../protocol/can/Iso11898SuspendAndExceptions.test) add selected service-level observations. | Link every legal FD DLC to a MAC send and receive check, including zero and the 16/20-byte boundary in both widths. Verify dominant RRS on transmit, the unused LLC fields, and ESI for active and passive transmitters under §§6.4.3 and 6.6.11.2–5. |
| Transmitter and receiver at ACK and EOF, F034, F039, F049 and F135 | [Classical ACK timing](../../../protocol/can/Iso11898ClassicalAckTiming.test), [FD ACK timing](../../../protocol/can/Iso11898FdAckTiming.test), [receiver trailer sampling](../../../protocol/can/Iso11898ReceiverTrailerSampling.test) and [acceptance filtering](../../../protocol/can/Iso11898AcceptanceFilter.test) isolate selected ACK windows, delimiter and receiver-validity decisions. | For each format, trace receiver-local valid-frame ACK, including filtered frames, and compare the receiver and transmitter completion boundaries under §§6.6.14–15. In FEFF, verify the transmitter's one- and two-sample ACK paths and index the receiver's delimiter, ACK and EOF samples. Treat valid frame reception and LLC indication as distinct observations. |
| Contender and previous transmitter, F050–F051 and F136–F137 | [Priority tests](../../../protocol/can/Iso11898Arbitration.test) cover different IDs, [remote arbitration](../../../protocol/can/Iso11898RemoteArbitration.test) covers the base data/remote contest, and this fixture covers the same-ID extended Classical/FD contest. | Complete the §6.6.17.4–5 cases at the extended ID and extended RTR boundaries and at SRR/IDE in same-base-prefix cross-width contention. Observe the actual base FDF comparison directly. Check that the contender uses its own sampled level near a propagation boundary. Under §§6.6.7 and 6.6.17.1, observe idle entry, release during intermission and access after passive suspend with an already queued frame. |
| Compatible receiver, FD-tolerant receiver and operating modes, F035, F040 and F052 | Clean vector validation and selected fault detectors are covered. [Controller modes](../../../protocol/can/Iso11898ControllerModes.test) and [monitor reception](../../../protocol/can/Iso11898ListenOnlyCrc.test) exercise restricted operation and silent monitoring. | Cover Classical reception by each applicable configured receiver and FD reception by both base- and extended-format capable receivers. Exercise the FD-tolerant receiver's FDF-triggered re-integration, including the 11-sample recessive run and its reset by either a dominant sample or a synchronizing edge under §§6.6.7.5, 6.6.10.3 and 6.6.17.2. Where monitoring is provided, verify internal dominant-bit feedback for ACK, overload and active error without a corresponding bus drive under §6.6.20. Apply the restricted-mode time-reference path only if that capability is offered. |
| PCS sampler and FD transmitter, F038, F041 and F053 | [Nominal sampling](../../../protocol/can/Iso11898NominalSampling.test), [rate-switch edges](../../../protocol/can/Iso11898RateSwitchEdges.test) and [FD co-winner SSP](../../../protocol/can/Iso11898CoWinnerTransmitterDelay.test) constrain selected modeled clocks and feedback delays. | Observe nominal and switched FD reception for both widths, including BRS disabled, and accepted timing across the supported clock and sample-point configuration boundaries under §§7.3.2–7.3.6. Observe same-frame loop-delay measurement, direct feedback and secondary sampling as applicable, the next primary-sample reaction, and the end-of-fast-phase exclusion in §7.3.4. |
| LLC user and recovery, F054–F055 | [Queueing](../../../protocol/can/Iso11898QueueingAndLoopback.test) shows re-selection after loss. [Saturated recovery](../../../protocol/can/Iso11898SaturatedBusOffRecovery.test) observes the bus-off and reset boundaries under traffic. | Trace request, confirm, indication and abort to the same storage handle, including the second-SOF processing boundaries and abort eligibility under §6.4.5.5. Establish reset and node-status notifications, the LLC transfer-status sequence and sustained bus-off recovery qualification under §§6.4.2, 6.5.6 and 8.1.4.4. Verify the selected SOF or frame-valid timestamp reference, or the prescribed zero values without timestamp support, under §§6.4.5.5 and 6.5.7. Track FD Light responder operation separately if Annex A is selected. |

Fault handling, including each applicable counter exception and the
interaction of multiple receivers, remains a separate Edge evidence
queue. The digital model leaves electrical layer and transceiver
interface requirements outside this review's scope.

## Verification

The fixture passed with one verified run in each of release and debug
using `tests/run-test` and the extended INET build at `413f502e0db5`.
The fixture SHA-256 was
`ea0194ba84564bb5732a55c42d106f77f17df52a2d41cc6e145458d6ce5ed3ae`.
The RODAS library SHA-256 values were
`051d61739771376e1cc571c0cb51b689e27ddd835f8f051404b8a9113d7d443a`
in release and
`d51ff79774fec2e3105068b9907af11bd8e4fa92efca195cbe6fa427446d2759`
in debug.

The [execution ledger](executions.csv) records both modes with their [input hashes](dependencies.csv).
