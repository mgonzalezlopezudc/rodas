# Review 86 · PLCA transmit opportunity at the invalid-beacon deadline

A queued participant with a 39-bit transmit opportunity started COMMIT and
DATA 100 ns before the nominal invalid-beacon deadline. The participant
returned to RESYNC at the deadline while DATA was still on the link, then
completed the transmission at its original PHY duration. The 40- and
41-bit runs reached the same deadline before starting any transmission.
A subsequent valid BEACON restored transmission at the participant's
own opportunity in all three runs. [Native fixture](../../../module/PlcaShortOpportunity.test)

## Stimulus and observed boundaries

The probe supplies carrier directly at the PHY-to-PLCA interface from
10 to 11 µs without a receive command. The probe observes tentative
SYNCING and opportunity ID 0 when carrier clears at 11 µs. An 8-byte
application payload has already reached the PLCA delay line at 9 µs.
At 10 Mb/s, ID 1 would begin after 39, 40 or 41 bit times of silence
in opportunity 0. The configured opportunities differ by one bit time
on each side of the nominal validation deadline at 15 µs.

| Run | Opportunity | Potential ID 1 before a valid BEACON | BEACON command | Recovered COMMIT and DATA |
| --- | ---: | --- | ---: | ---: |
| 0 | 39 bits | ID 1 at 14.9 µs, COMMIT then DATA | 100.005 µs | 105.905 µs |
| 1 | 40 bits | No ID 1 or PHY start at 15 µs | 30.005 µs | 36.005 µs |
| 2 | 41 bits | No ID 1 or PHY start at 15.1 µs | 30.005 µs | 36.105 µs |

For run 0, the probe supplies a peer COMMIT through the link at 90 µs
after the first DATA transmission ends. The participant reports the
command at 90.005 µs and does not advance its old opportunity. The
application offers a second payload at 99 µs. In runs 1 and 2, the
original payload remains available for the recovered opportunity. The
valid BEACON lasts 2 µs and travels over a 1 m link with a 5 ns
propagation delay. Its end starts opportunity 0 and another opportunity
interval elapses before ID 1. The probe correlates each PHY DATA signal
with its application offer by packet tree ID and checks its completion
through 180 µs.

## Standard and limits

IEEE 802.3cg-2019 §148.4.4.4 defines the invalid-beacon interval as
4000 ns with a tolerance of ±400 ns. Figure 148–3 starts the timer when
a participant enters SYNCING without a BEACON command and returns the
participant to RESYNC when the timer expires. Figure 148–4 allows
tentative synchronization when carrier clears during beacon detection.
COMMIT requires an active local opportunity, a pending packet and idle
carrier. The 2022 consolidation retains these timer and control
conditions in §148.4.4.4 and Figures 148–3 and 148–4. The printed page
ranges are 234–237 in the amendment and 5940–5943 in the consolidation.
[IEEE 802.3cg-2019 source pin](../../../../doc/project/evidence/standard/ieee/802.3cg-2019/sources.csv) ·
[IEEE 802.3-2022 source pin](../../../../doc/project/evidence/standard/ieee/802.3-2022/sources.csv)

The test fixes the timer at its nominal value and checks that validation
expiry takes effect before an opportunity due at the same simulation
time. The specified timer tolerance can put expiry on either side of
these closely spaced opportunities. Continued in-flight DATA after
RESYNC is a model behavior. The setup supplies carrier at the service
boundary and does not establish waveform qualification, the electrical
timing budget in Equation (148–1), frame delivery or status readback.
[Review 76](../76/README.md) covers BEACON arrival at the nominal deadline.

## Reproduction

All three runs passed in release and debug at RODAS base
`fb196ca329ce2541b84bc3214c736e5292dc7395` with OMNeT++ 6.5.0 and INET
base `413f502e0db5d3bb6f1e8c37e8776fc2a9fea551`, staged tree
`39544ff9c850f9cfde76c44488a152466a370540`. The fixture SHA-256 was
`b53cfb6b613a8d6c5f13c075f962232e84a5ecfe2d506a174711a59629ff6057`.

Point `INET_ROOT` to the built extended INET tree and run from the
RODAS checkout root.

```bash
set -e
mkdir -p out
export TMPDIR="$PWD/out"
source setenv
export OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials'
for mode in release debug; do
    MODE="$mode" tests/run-test tests/module/PlcaShortOpportunity.test
done
```

As a release control, remove only the participant's `plca.typename`
setting from a scratch copy of the fixture and select each run
individually with `tests/run-test --runs N FILE.test`. INET failed run 0
because it did not report RESYNC at the nominal deadline. It failed runs
1 and 2 on PHY starts at 15 and 15.1 µs, respectively.

The [execution ledger](executions.csv) records both commands and the [input manifest](dependencies.csv) identifies the tested sources.
