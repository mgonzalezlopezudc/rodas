# Review 70 · Classical CAN and CAN FD controller and shared bus

**Survey is supported for the modeled Classical CAN and CAN FD controller
and shared bus under ISO 11898-1:2024.** The [claim map](survey.csv)
covers 169 current claims in 49 files at `806533e7`. The register
classifies 68 as supported and 101 as model regressions. For 23 of the
169, the map identifies the applicable part of a mixed-format claim.
These counts describe the surveyed evidence, including model observations
outside the native protocol suite.

## Survey boundary

The third edition of [ISO 11898-1](../../../../doc/project/evidence/standard/iso/11898-1-2024/sources.csv)
is the normative basis. Its PDF matches the pinned SHA-256 digest and
the local clause index is fresh. The edition replaces ISO 11898-1:2015.
The [edition requirements](../../../../doc/project/evidence/standard/iso/11898-1-2024/requirements.csv)
and [Review 46 role IDs](../46/features.csv) identify the actors and
applicable conditions. The claim map retains the [register's original
classification and reference](../../../quality/claims.csv). Its related
ISO clauses locate the behavior being surveyed and can also accompany
a model regression.

The survey screened 319 claim IDs for CAN references and direct
controller or bus observations across 49 revisions of the register.
Every historical candidate ID remains in the current register. Earlier
wording of can-133 and can-159 is superseded. The queueing test checks one
particular reselection after loss, and the synthetic arbitration marker
test checks the transmit error counter for the seeded failure. Neither
historical wording adds coverage.

Each excluded row records the reason. CAN XL frame coding, arbitration
outcomes specific to XL, XL timing and fault signaling belong to the XL
profile. Mixed fixtures contribute when they isolate a Classical or FD
result. For example, can-053 contributes the CBFF-before-FBFF order from
the same-ID contest, and can-075 and can-076 contribute the FD controller's
configured reaction to an incompatible frame. Annex A defines a separate
CAN FD Light responder with commander-triggered transmissions and
different error and overload handling. No active claim exercises that
role. SocketCAN serialization, higher-layer transport and application
behavior, and electrical limits are outside the survey. The five
example checkers contribute selected direct observations of MAC
arbitration, timestamps or controller readiness.

## What the evidence supports

| Role | Observation and limit |
| --- | --- |
| F031–F033 and F185 · Classical encoding and service | The [reference vectors](../../../unit/CanFrameVectors_1.test) cover base data and extended remote encoding. The [DLC service fixture](../../../protocol/can/Iso11898DlcService.test) checks eight bytes for explicit DLCs 8 through 15 in both identifier widths under §6.6.10.3 and Table 5. This supersedes the earlier model report's caveat about an explicit data DLC of 15 at the MAC. The [remote arbitration fixture](../../../protocol/can/Iso11898RemoteArbitration.test) observes the first contention and the remote retry for a matching base ID. |
| F034–F035, F039–F040 and F049 · ACK and validation | The [acceptance filter fixture](../../../protocol/can/Iso11898AcceptanceFilter.test) checks ACK with and without upper delivery. Under §§6.6.11.5–6, the [FD timing fixture](../../../protocol/can/Iso11898FdAckTiming.test) distinguishes a delayed first dominant sample, overlapping ACKs, both ACK opportunities missed and a dominant delimiter. The [Classical trailer fixture](../../../protocol/can/Iso11898ReceiverTrailerSampling.test) gives independent evidence for the penultimate and final EOF distinction in §6.6.15.2. The can-111, can-113 and can-NT02 checks linked to F034 in Review 46 exercise that rule on XL traffic with error signaling enabled. |
| F036–F038 · FD coding and rate switch | The [FD vectors](../../../unit/CanFrameVectors_1.test) exercise both identifier widths, the CRC-17/21 boundary and fixed stuffing. The [BRS fixture](../../../protocol/can/Iso11898CanFdBrs.test) observes indexed sample offsets and fast-rate occupancy for its selected payload. Aggregate occupancy cannot locate inserted bits. |
| F041 and F053 · local bit timing | The [nominal sampling fixture](../../../protocol/can/Iso11898NominalSampling.test) distinguishes a one-quantum cap from a two-quantum correction. The [FD co-winner fixture](../../../protocol/can/Iso11898CoWinnerTransmitterDelay.test) varies the two transmitters' delays. The precise SSP phase intervention in can-163 uses XL and does not substantiate the FD configuration of F041. Section 7.3.4 calls for a measured loop delay on each transmitted frame and reaction at the following primary sample. The FD claims observe selected modeled delays and their effects. |
| F050–F052 and F135–F137 · arbitration and controller modes | Contenders withdraw and re-arbitrate under §§6.6.17.3–5; the [arbitration intervention](../../../protocol/can/Iso11898ControllerDecisions.test) changes the monitored first identifier sample to distinguish an actual decision from a fixed order. The [controller mode fixtures](../../../protocol/can/Iso11898ControllerModes.test) exercise restricted operation, which §6.6.19 makes optional for nodes without XL support. The [listen-only CRC fixture](../../../protocol/can/Iso11898ListenOnlyCrc.test) checks silent reception and error handling. Internal dominant-bit feedback under §6.6.20 remains open. |
| F054 and F055 · confinement, recovery and service | [Bus-off and recovery under load](../../../protocol/can/Iso11898SaturatedBusOffRecovery.test) observes TEC thresholds, absence of data or reported ACK contribution from the bus-off node, and reset at the 128th modeled idle group after the restart request under §8.1.4.4. The reset timing is a scenario choice following a restart request. The MAC service observations cover selected packets, tags and simulation-clock samples. A hardware timestamp at a specified bit position and time-provider operation remain outside this evidence. |

The modeled sampler exposes reported wire levels and decisions in selected
configurations. Several older fixtures use analytical propagation,
unstuffed frames or scripted fault inputs. These are bounded observations
of the simulation and cannot establish electrical-layer conformance.

## Evidence needed for the Edge target

The [requirements catalog](../../../../doc/project/evidence/standard/iso/11898-1-2024/requirements.csv)
groups obligations by role. Expand each applicable group into its
mandatory normal paths and prohibitions before assigning Core or Edge.
For example, §6.6.17.5 gives a same-identifier priority rule for both
base and extended data frames. The native same-ID contest covers the
base Classical-over-FD result. The comparator covers the corresponding
extended priority in isolation. An extended Classical/FD contest should
check the transmitted and sampled FDF levels, the losing node's
withdrawal and transition to reception, and the identity of its later
retry. This would connect the comparison to the actual MAC decision.

For FD transmitter-delay compensation, vary the loopback edge around
the primary sample without changing the bid or the receiver clock.
Compare the measured delay and secondary sample point (SSP), then check
the following primary sample and error-flag start. Add a case where an
SSP near the end of the fast phase crosses into the nominal phase, for
which §7.3.4 disables that fast-phase bit-error decision. This separates
the timing of detection from the eventual error indication. For fault
confinement, observe a transmitter and at least two receivers through
each applicable counter exception, including the observed polarity and
whether either receiver still validates the frame.

## Replay

Both release and debug passed all 44 native files in the survey and six
additional CAN fixtures outside its scope. The five example checkers
were classified from their claims without replay. The [ledger](executions.csv)
lists each invocation with its fixture digest. Use the [recorded inputs](dependencies.csv)
from `806533e7` with the extended INET build. The CAN library predates
the subsequent queue, timing and bus edits.

## Release follow-up

After rebuilding the changed CAN sources, all twelve fixtures needed
for the verified CAN and ISO-TP assessments passed in release. The
[follow-up ledger](4c1ea13b/executions.csv) and [input manifest](4c1ea13b/dependencies.csv)
identify this build separately. The release library had SHA-256
`4c1ea13b2e577d9e0054c617a0597c29d65e6bf397d958c39efbde254f1abff9`. The fixture,
library and tracked input digests matched before and after the replay.
The debug results above apply only to the original build.
