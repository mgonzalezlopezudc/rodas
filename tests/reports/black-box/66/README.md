# Review 66 · PLCA recovery after one lost beacon

**A live participant skipped its opportunity after losing one whole beacon
and transmitted after the next beacon.** [The fixture](../../../module/PlcaBeaconRecovery.test)
uses three Ethernet PLCA hosts on one simulated 10 Mb/s mixing segment.
A directional channel erases the second beacon only on the receive branch
of participant 1. Participant 2 receives all coordinator beacons. Both
applications offer one frame during the second beacon, and participant 1's
frame reaches the PLCA delay line before participant 2 sees opportunity 1.

The test compares beacon arrivals on both branches against the coordinator's
physical transmissions and the configured propagation delay. It checks that
participant 1's opportunity ID advances beyond the configured IDs during the
missed cycle and never returns to 0 or 1 in that interval. Participant 2
commits and sends data at its own ID during that cycle. Participant 1
returns to ID 0 once after the next beacon and commits and sends data at
ID 1. The test allows exactly one COMMIT and one data start per participant
through 200 µs.

## Standard and limits

[IEEE 802.3cg-2019](../../../../doc/project/evidence/standard/ieee/802.3cg-2019/sources.csv),
§148.4.4.6, assigns ID 0 on entry to SYNCING in Figure 148–3
(printed p. 236). Figure 148–4 (p. 237) increments the ID at
NEXT_TX_OPPORTUNITY and requires an active local opportunity with a
pending packet and idle carrier before COMMIT. Erasing the whole beacon
also removes its carrier, so the participant keeps counting across this
missed cycle until it receives the next beacon. INET reports its reset
when the first opportunity begins, and the fixture checks the cycle
boundary and transmit decisions.

The invalid-beacon timer of §148.4.4.4 (p. 234) applies when apparent
beacon activity starts synchronization without a valid BEACON command.
That path and the participant's ID 255 transition back to RESYNC remain
open model limitations. Management reporting, dynamic PHY enable and PHY
reset remain outside this scenario. [Review 62](../62/README.md) provides
the complementary scripted status evidence.

## Reproduction

The [execution ledger](executions.csv) identifies the [tracked inputs](dependencies.csv).
The fixture and the existing [status fixture](../../../module/PlcaStatus.test)
passed in release and debug at RODAS base `0e1b8f95` with the extended INET
tree `39544ff9c850f9cfde76c44488a152466a370540`. Point `INET_ROOT`
to a built copy of that tree. A release control using an ordinary link in
place of the erasure channel produced the expected failure for participant 1's
beacon sequence.

```bash
set -e
mkdir -p out
export TMPDIR="$PWD/out"
source setenv
export OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials'
for mode in release debug; do
    MODE="$mode" tests/run-test tests/module/PlcaBeaconRecovery.test
    MODE="$mode" tests/run-test tests/module/PlcaStatus.test
done
```
