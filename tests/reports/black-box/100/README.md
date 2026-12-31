# Review 100 · FlexRay startup acceptance at both signed limits

A TT-D non-coldstart receiver accepts startup copies at both signed limits
of its configured 281-microtick range. A copy one tick outside the range
still contributes its synchronization measurement. After the receiver has
observed its first two-ID pair, it aborts at the end of the next even
cycle if neither copy of the second ID qualifies. When the second ID
qualifies on a different channel in each cycle of the pair, the receiver
instead aborts at the end of the odd cycle.
[Fixture](../../../protocol/flexray/FlexRayStartupAcceptanceLimits.test)

## Startup and transmission

Host commands configure and start the receiver. Two sending PHYs provide
scripted frames from separate positions on a passive trunk. ID 1 on A
establishes the initial schedule in cycles 0 and 1, and its later copies
qualify throughout. The two IDs supply a qualifying pair in cycles 2
and 3. The next pair distinguishes the six profiles.

| Runs | ID 2 in cycles 4 and 5 | Required result |
| --- | --- | --- |
| 0 and 1 | At +281 on A or −281 on B in both cycles. The other channel is outside the range. | Enter NORMAL_ACTIVE at the end of cycle 5. |
| 2 and 3 | Both copies at +282 or −282 in cycle 4. | Abort from INTEGRATION_CONSISTENCY_CHECK at the end of cycle 4. |
| 4 and 5 | At +281 on A then B, or −281 on B then A. The other channel is outside the range in each cycle. | Abort from INTEGRATION_CONSISTENCY_CHECK at the end of cycle 5. |

Every profile requires the same four entry states through
INTEGRATION_CONSISTENCY_CHECK followed by exactly one outcome. Positive
profiles ending in cycle 5 transition at 30.100000 ms. Negative profiles
ending in cycle 5 transition at 30.099725 ms because the offset is −11
microticks. The two early aborts occur at 25.100000 ms. All six receivers
have a slot 3 payload configured. Through 30.4 ms only the active
receivers may transmit, each sending one non-null ordinary channel A
frame at its corrected cycle 6 slot 3 action point.
[FlexRay Protocol 3.0.1 §§7.2.4.5, 7.2.4.14 and 8.6.3, Figures 7-23 and 8-18](../../../../doc/project/evidence/standard/flexray/protocol-3.0.1/sources.csv)

## Wire-derived measurements

The observer uses the message tree ID, which survives the junction's
copying, to match each scripted frame to its receive start. It checks
the configured 400 ns A or 625 ns B link delay. From the observed start,
the test adds 1,375 ns to reach the strobe of the second bit of the first
byte start sequence. This follows from the 11-bit transmission start
sequence, the two subsequent bit periods and the three-microtick delay
from the aligned edge to the modeled strobe. The test subtracts the
receiver's 54-microtick decoding compensation and the corresponding
channel's 13- or 29-microtick delay compensation. Subtracting the
independently predicted action point and dividing by 25 ns gives the
signed deviation. Exact cycle, ID and channel matching makes a lost,
mislabelled or duplicate measurement fail. The timing calculation covers
tick-aligned edges at nominal oscillator frequency.
[FlexRay Protocol 3.0.1 §§3.2.4, 3.2.6 and 8.5.3, Figures 3-11 and 8-14](../../../../doc/project/evidence/standard/flexray/protocol-3.0.1/sources.csv)

The test uses these wire-derived deviations to predict qualification and
the timing correction. It takes the smaller deviation across ID 2's
channels, then the midpoint of the two IDs for offset. For the rate,
it averages ID 2's two same-channel differences, takes the midpoint with
ID 1's unchanged deviation and applies two microticks of damping. The
odd-cycle result in cycle 5 is +3 or −3 microticks. In the negative
profiles, the −302-microtick copy is essential to obtain the −11-microtick
offset. The correction status must remain valid in both abort cases
through the final completed cycle. The test covers startup driven by
scripted frame sources and the receiver's first data cycle. At the slot 3
action point the positive rate adds one tick. The negative rate rounds
to the nominal interval, so this transmission alone cannot show whether
the receiver applied the negative rate.
[FlexRay Protocol 3.0.1 §§8.6.1–8.7 and Figures 8-16–8-18 and 8-25](../../../../doc/project/evidence/standard/flexray/protocol-3.0.1/sources.csv)

## Reproduction

Release and debug each passed all six verified runs. The fixture SHA-256
is `e1ce9d4a06399fc2f0ebdf2eba7b1fa60ec891bdff68cabd1d846600326dc352`.
The FlexRay sources at RODAS
`7492eee2e69f0a62770a6bf6fb32ad7ce91b410b` were unmodified. The
environment uses OMNeT++ 6.5.0 (build `261029-ccd51e11a4`) and INET
`413f502e0db5d3bb6f1e8c37e8776fc2a9fea551` extended to tree
`39544ff9c850f9cfde76c44488a152466a370540`. Select the extended INET
build and run both modes.

```bash
set -e
mkdir -p out
export TMPDIR="$PWD/out"
source setenv
export OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials'
for mode in release debug; do
    MODE="$mode" tests/run-test tests/protocol/flexray/FlexRayStartupAcceptanceLimits.test
done
```

[Execution ledger](executions.csv) · [Input manifest](dependencies.csv)
