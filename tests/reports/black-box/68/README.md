# Review 68 · FlexRay TT-D startup and clock correction

**Survey is supported for distributed startup and clock correction under
FlexRay Protocol Specification 3.0.1.** The [claim map](survey.csv)
covers 72 claims in 33 files. Of these, 47 directly check requirements
and 25 describe model behavior. All 33 files and a separate partial-wakeup
control passed in release and debug. The [ledger](executions.csv) records
34 fixtures per build, including the two module and unit checks outside
the 37 protocol runs in each build.

## Survey boundary

The [edition fingerprint](../../../../doc/project/evidence/standard/flexray/protocol-3.0.1/sources.csv)
identifies the source. The [catalog](../../../../doc/project/evidence/standard/flexray/protocol-3.0.1/catalog.md)
separates startup and synchronization. Each row gives a claim ID, a
fixture, the nearest [Review 46 role](../46/features.csv) and the original
basis. The role groups related observations, including regressions. Use
the claim basis and the [claim register](../../../quality/claims.csv)
for the actual limit. The mixed topology observation maps to both the
integrating controller and the integrator profile.

The survey screened 226 register entries matching FlexRay, TT-D or
coldstart at `0e1b8f95`. No retired matching claim ID was found across
the 48 revisions of the register through that commit. The scope excludes
frame coding, scheduling, physical wakeup, buffer ownership and general
configuration checks. For example, flexray-018 includes rejection of
unsupported modes and flexray-159 checks sleeping-channel buffer retention.
The recovery parameter range in flexray-019 is relevant to passive exit.

| Role | Configuration and observation |
| --- | --- |
| F068 · coldstart | The long-listen controls use 400,242 microticks, twice the sum of the 200,000-tick cycle and the 121-tick rate limit. Keep the 4,000 and 20,000-tick accelerated runs as regressions. Separate quiet restart, noise, CAS and header abort from a successful join. |
| F069 and F144 · integration | Count distinct identities across the two channels. Late integration varies the second identity around the timing limit, and the active-star case observes both startup IDs and correction status before activation. |
| F070 · correction | Separate measured offset, same-channel pairs, damping, clipping and application to the local grid. Scripted drift with synchronization disabled is a clock control. |
| F071 and F187 · state | Threshold, omission and wrap cases distinguish passive entry, recovery credit, recovery disabled and halt. Parameter acceptance alone cannot demonstrate a state transition. |

## Next clock measurements

Section 8.6.3 and Figure 8-18 require a common channel and slot in
consecutive cycles for a rate pair. An A sample followed by B cannot
supply that pair. The [rate fixture](../../../protocol/flexray/FlexRaySyncRatePairing.test)
first splits the channels, restores A for two pairs and omits the odd
sample of the next pair. It observes rates 4 and 8 and then retention
of 8. Its even-cycle duration checks use a 25 ns microtick, so a rate
of 8 adds 200 ns to 5 ms. Retaining a reported value alone cannot
establish its later application.

For the next Dynamics experiment, record cycle starts and correction
status at every boundary, plus the measured deviation by slot and
channel before selection. Repeat with A and B exchanged. Restore both
channels with unequal signed differences and independently truncate
the average toward zero before applying the configured damping and
limits. Compare the signed integer terms exactly. For a fixed 25 ns
microtick and zero drift, require the calculated even-cycle duration
at simulation resolution. For the separate scripted oscillator control,
allow one nominal microtick against the integrated frequency trace.
Probe the odd-cycle distribution one simulation tick before and at the
predicted macrotick transition, as in the [offset test](../../../protocol/flexray/FlexRaySyncOffsetBoundary.test).
These proposed tolerances apply to the model configurations. Survey
does not qualify the full control loop or the electrical layer.

## Reproduction

Select the [recorded extended INET inputs](dependencies.csv) and build
both modes. Run in Bash from the checkout root.

```bash
set -e
mkdir -p out
export TMPDIR="$PWD/out"
source setenv
export OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials'
for mode in release debug; do
    MODE="$mode" tests/run-test --jobs 3 --keep-going \
        tests/protocol/flexray/FlexRay{Ttd*,Sync*,Normal*,PassiveClock*}.test \
        tests/protocol/flexray/FlexRay{ActiveStarCluster,ScriptedDrift}.test \
        tests/module/FlexRayInvalidConfiguration_1.test tests/unit/FlexRayClockCorrection_1.test
done
```
