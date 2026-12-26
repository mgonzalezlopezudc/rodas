# Twelfth independent review of RODAS tests

**Check that every selected run finishes its observations before accepting a file as passed.** The most consequential gap affects 24 native fixtures. A forced reduction from 14 runs to one still produced PASS in both builds. A separate replay of the unmodified fixtures found all 117 expected runs per build. The experiment exposes a way the runner can miss a future omission. It found no missing run in that replay.

The review covers RODAS `85c6f4a52f0c075ea4d9fcd51f88157b69b4d6d0` on 26 December 2026. Start with the [controls and diagnostics](controls.md) for reproduced findings, the [file assessments](assessments.csv) for individual tests and [standards evidence](standards.md) for missing cases and unresolved interpretations.

## What to fix first

1. **Check the run range and a completion marker for every run.** [The runner](../../tests/run-test#L36) reads the default range but [skips validation](../../tests/run-test#L163) for non-protocol output unless the caller supplied `--runs`. In [SumoSpeedControl](../../tests/misc/sumo/SumoSpeedControl.test), runs 12 and 13 exercise overlapping speed limits on two backends. Both can skip their final comparisons while earlier runs supply the shared success message. Check the header sequence even without a protocol verdict. Bind each required marker to its run and preserve the expected-error case. For fixtures with multiple named programs, check their mapping to runs.
2. **Require completion of timed checks.** [The tester](../../tests/protocol/support/RodasProtocolTester.cc#L12) catches unfinished concurrent windows. A pair of ordered 20 ms exclusions still passed after only 10.001 ms of simulation. Track unfinished timed steps separately from watches intended to last until simulation end. Both [vehicle chain](../../tests/misc/sumo/AutomotiveEventChainCanvasVisualizer_1.test#L84) and [roadside exchange](../../tests/module/PacketExchangeCanvasVisualizer_1.test#L110) probes also printed success after a stop at 1 ms, before their first samples. Count the expected sample times and require each scheduled FlexRay overflow, synthetic input and policy check to complete.
3. **Strengthen release evidence where the behavior matters.** Delaying the [dynamic host](../../tests/misc/sumo/SumoDynamicHost.test#L152) send beyond the run exposed a missing transmission in debug. Release still passed. Keep the debug assertions and enforce required release comparisons unconditionally. The [VAM codec test](../../tests/unit/VamCodec_1.test#L11) already does this. A deliberately wrong field value failed both builds.

For example, the same aggregate PASS can correspond to three different levels of evidence.

| SUMO speed test | Headers observed | Finish markers | Result |
| --- | ---: | ---: | --- |
| Ordinary replay | 14 | 14 | Pass |
| Force only run 0 with default selection | 1 | 1 | Pass |
| Return before the final arbitration checks in runs 12 and 13 | 14 | 12 | Pass |
| Select only the altered run 13 | 1 | 0 | Fail |

The last two rows isolate the limitation of a shared stdout match. A test can emit its marker without exercising its comparisons too. For this reason the two canvas probes also need a check inside the fixture.

## Which claims deserve a narrower interpretation?

| Claim | What the review supports | What would distinguish a stronger claim |
| --- | --- | --- |
| [radio-081](../../tests/protocol/itsg5/SpatemDissemination.test#L69) | Unknown and indefinite times both yield no finite end. Substituting one for the other passed. | Round-trip both wire values and compare their raw meanings separately. |
| [sumo-025](../../tests/misc/sumo/SumoItsG5.test#L216) | At least one roadside CAM arrives after removal in debug. Ignoring earlier reception did not fail. | Require matching roadside receipts on both sides of removal before claiming continuity. |
| [sumo-037](../../tests/misc/sumo/SumoLaneAreaDetector.test#L25) | Debug checks occupancy and halting counts at five samples, plus low speed at 4.4 s. | Measure speed or position change at the presumed moving samples. Zero qualifying halts with a 0.5 s threshold leaves brief stops possible. |
| [can-133](../../tests/protocol/can/Iso11898QueueingAndLoopback.test#L97) | After arbitration loss, 0x100 is submitted before 0x300. | Capture the losing bid identity and match it to the later submission. |
| [flexray-055](../../tests/protocol/flexray/FlexRayActiveStarWakeupInFlight.test#L50) | The received bit vector, offset, start and subsequent idle time agree. | Check the received signal duration directly to exclude a wrong suffix duration hidden by the idle indication. |
| [python-006](../../examples/automotive/awareness/check.py#L33) | The captured DENM header station, event position, detection time and sequence are checked. | Compare the originating station inside ActionID too. An altered origin passed, while an altered sequence failed. |

The full register often qualifies a short claim in its evidence column. For example, `can-189` already excludes elapsed time for the minimum XL length. The regular Vanetza run replays stored packets and the driver record already limits peer verification to the full driver path. Several old references to runner lines 81–108 now point to build logic. See lines 36–43 and 158–189 for selection and validation.

## What held up under challenge?

- Reversing the LIN sporadic list failed at the correct header. Reversing its expected order as well passed. The mirrored FlexRay A-first case also passed. Keep these controls to protect the preference rules.
- In the GeoNetworking congestion case the later high sample occurred 54.88135023 ms after the input dropped. Replacing the final saturated report with zero in the separate CAM fixture failed the interval comparison. These controls addressed two concerns from static review.
- Both independent VAM encodings matched. The Salzburg release checker observed the 0.95 s rider report at 0.950200013 s normally and 0.950350110 s under competing traffic. Both applied braking at 0.952146075 s. These timestamps establish the sampled scenario only.
- The seven [standards questions](standards.md) remain open. The strongest additional receiver case is an out-of-sequence ISO-TP Consecutive Frame. The suite already exercises correct numbering through wrap. An invalid sequence needs an abort and an observable upper-layer error.

## Scope and evidence

Six independent reviewers used fresh contexts, one for each group. They derived observations, failure conditions and limits from test-side sources before comparing statements and references stripped of verdicts and prior explanations. They did not receive production implementation sources, prior audit findings or execution logs. The follow-up experiments and evaluation of the existing register were separate. These are suite reviews. They do not replace the per-file review required when changing a registered test or claim.

| Review group | Files | Registered statements compared |
| --- | ---: | ---: |
| CAN | 43 | 227 |
| FlexRay | 82 | 199 |
| ISO-TP, LIN, SOME/IP and other native fixtures | 17 | 86 |
| Wireless and ITS, including VAM | 29 | 156 |
| SUMO and related native fixtures | 27 | 95 |
| Python and shell, including smoke and the peer driver | 39 | 213 |
| **Total** | **237** | **976** |

[Assessments](assessments.csv) contain one row per file, with the original claim IDs, source locations, observations and limits. The 69 files with review notes include scope qualifications, citation corrections, gaps and concerns resolved during the probes. The number of notes is not a defect count. A blank note means no specific correction was proposed. This audit does not assign a new verdict to every claim or change the [quality register](../../tests/quality/claims.csv). Its 308 supported, 661 regression, seven unresolved and zero weak entries describe the starting classification. Neither that count nor the number of successful controls measures standards coverage.

The [previous full review](../automotive-eleventh-review/README.md) covered 229 files at `cdd9f86`. Of those, 53 changed and 176 retained their source bytes. Eight files were added. Shared helper changes can affect unchanged fixtures. The [input manifest](inputs.sha256) identifies the registered files, selected helpers, configuration and source references. It is relative to the repository root and uses the sibling checkout names of the review environment. The separate AUTOSAR SD R24-11 download had SHA-256 `b32141ff49a4f613b9c6238af50f6a9d9896f2fa96711d707de6ae701db4c596`.

## Execution

The local runs used OMNeT++ 6.5.0 build `261029-ccd51e11a4`, extended INET tree `a89dc9f21ee31a6dc6c08a23764506a74545fb8c`, SUMO 1.25.0 and the matching RODAS extended libraries. The [test guide](../../tests/README.md) describes the environment. Build each mode before running it. The registered configurations supply their own seeds, limits and run ranges.

| Check | Result |
| --- | --- |
| [Native fixtures](runs.csv) | All 198 fixtures passed in each build with zero skips. The runner explicitly verified 272 runs across 139 fixtures per build. The remaining 59 use other output checks. |
| [Separate non-protocol replay](ranges.csv) | 24 files, 117 selected runs per mode, each with a matching finish and one completion marker. |
| Smoke | All 12 extended scenarios passed in each mode, including ITS-G5 Profile 2. |
| Python | All 103 checks under `make check-python` and three separate feature migration tests passed. |
| Selected scenarios | The Salzburg release checker passed all 18 invocations. The Queue traffic awareness case passed in both builds. |
| [Controlled changes](controls.csv) | 34 records per mode. These include expected passes, deliberate rejections and diagnostic probes. All eight ISO-TP and congestion-word mutations per build failed at the intended assertions. |
| Interoperability | Native replay and independent VAM encoding checked. No live external Vanetza peer run. |

The tests were run locally. The debug rebuild completed with four compiler warnings about hidden overloads. Only the selected scenario checks above were rerun outside the native, smoke and unit suites. A separate range replay was repeated against the rebuilt debug library. Each native log digest covers one fixture block, starting with its runner header. The control digests cover individual command logs, one diagnostic line for each of the existing guard and byte controls, or the four-line Queue comparison per mode. These hashes identify this execution. Temporary filenames and run IDs vary on a new run.

### Reproduce the main checks

With the matching installations and INET protocol test library available, use Bash from the repository root.

```bash
set -e
export INET_ROOT=/path/to/extended-inet
source ./setenv
python3 tests/quality/report.py --revision HEAD
make check-python
python3 -m unittest discover -s tests/misc/featurestate
mapfile -t fixtures < <(git ls-files 'tests/*.test')
for mode in release debug; do
    make -j5 MODE="$mode"
    MODE="$mode" OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials' \
        tests/run-extended --wired-ned --reuse-probe-rules --reuse-launcher \
        --jobs 5 --batch-generate --keep-going "${fixtures[@]}"
    MODE="$mode" tests/smoke --jobs 3
done
python3 showcases/wireless/itsg5/salzburg/check.py
python3 audit/automotive-guard-followup/controls.py
python3 audit/automotive-standards-followup/controls.py
```

See the [disposable control instructions](controls.md#reproducing-the-probes) for the selection, timing and callback experiments.
