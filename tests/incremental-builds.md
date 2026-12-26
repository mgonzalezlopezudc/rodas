# Incremental native builds

The [first extended
run](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51641451208) of
`c04c60f` took 6 min 35 s. A [repeat on the same
commit](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51644016174)
took 3 min 14 s. Both passed all 197 fixtures with the same 272 verified runs
per mode.

Look at what the compiler rebuilt. In each mode the first run recorded 69
FlexRay cache misses and 31 CAN misses. On the repeat, all 195 native compiler
calls per mode hit the cache. Across the whole job debug hit 333 of 334 calls
and release hit all 334.

## Reproducible message descriptors

RODAS explicitly marks its 17 mutable enum fields `@editable(true)`. OMNeT++ inspectors and descriptor calls can therefore set them consistently. This property leaves the typed C++ accessors, enum values and serialization rules unchanged.

In the [first](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51846477419) and [second](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51846481558) stock trials, four debug objects and one release object missed the cache on each first build. Every miss compiled generated message code. Repeating the build on the same machine reused all the objects. [Restoring a fresh archive](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51846976106) still left five debug misses. [Waiting two seconds](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51847194240) before recompiling against a separate copy of the same archive left the same seven debug misses in that trial.

The OMNeT++ 6.5.0 [message analyzer](https://github.com/omnetpp/omnetpp/blob/ccd51e11a4abcb2052cdccfb9e3ae8e02c6a389f/src/nedxml/msganalyzer.cc#L472-L474) reads the field type's `isEditable` flag when choosing the default. The [enum initialization](https://github.com/omnetpp/omnetpp/blob/ccd51e11a4abcb2052cdccfb9e3ae8e02c6a389f/src/nedxml/msganalyzer.cc#L700-L767) leaves that flag unset. In 12 local generations of all 23 stock message files at `51a4129`, eight generated C++ files each had two versions. For example, one `CanErrorInd` descriptor exposed setters for `errorType` and the other omitted them. ccache correctly distinguished those inputs.

With the explicit properties, all 46 generated headers and sources were identical across 12 further generations. The generated header differences from the original were confined to annotation comments. This is a RODAS workaround for the pinned generator. It does not repair other projects using that version.

## Compiler archive key

The [key trial](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51846773661) changed a CAN NED file and then a CAN message definition on disposable runners. Only the message edit changed the RODAS compiler archive key. NED files are read at runtime and still participate in the smoke and native comparison fingerprints. When migrating from the previous archive format, CI restores compatible objects by prefix and saves the new selection after successful checks.

## Which files trigger rebuilds?

At `5269472`, every FlexRay fixture included the full controller definition through the inline epoch and observation helpers in `FlexRayTestSupport.h`. A change to the controller layout could invalidate all 69 probes. CAN observers inspect the generated `CanSignal` directly or inherit its definition through the bus and MAC headers. The earlier performance series changed both the controller layout and the signal schema, as well as four fixtures. A cache miss alone cannot identify which input triggered it.

The CAN PHY now includes the generated signal definition in its implementation. The FlexRay controller header declares the PHY event type and includes its packet dependency directly. The implementation files include wire events where needed, and the buffer event definition is included by the controller implementation and test support. This narrows dependencies for translation units such as clock synchronization. It leaves the dependencies required by the fixture helpers intact.

At that revision, Clang dependency lists (`-MM`) for the 38 CAN and 69 FlexRay generated probes show that 30 still depend on `CanSignal_m.h` and 69 still depend on `FlexRayController.h`. The [first run with family reporting](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51645213635) recorded 26 CAN and 69 FlexRay misses per mode after the include changes. These counts describe that particular edit.

The CAN PHY needs the bitstream and stuffing mode in its interface. Only the implementation needs the timing algorithms. Separating those types into `CanFrameBitstream.h` removed `CanBitTiming.h` from all 26 probes that previously included it. Existing users of the timing header still get both types. Changing a bitstream field can still trigger all 26 rebuilds.

A local debug comparison used four workers and a fresh ccache directory per version. After populating each cache with the same 26 probes, I appended a harmless `static_assert(true, "changed timing");` to `CanBitTiming.h` and repeated the batch. All four batches matched the reference fixture names and verified run counts. Before the split, 26 probes missed and only the shared tester hit. After the split, all 27 compiler calls hit. Probe builds fell from 91.41 to 4.91 worker seconds. Elapsed time including simulations fell from 47.76 to 23.52 seconds. This single comparison measures an edit confined to the timing header. It excludes rebuilding the RODAS library.

## FlexRay controller dependencies

A [warm extended run of 5269472](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51655842050) hit all 334 compiler calls per mode, including 195 native calls. Native checks took 72.36 seconds in debug and 43.12 seconds in release. Both modes passed 197 fixtures and verified 272 runs.

The extended runner now compiles `FlexRayTestSupport.cc` once alongside the common tester when the selection includes FlexRay protocol fixtures. That file registers the host and implements the methods that access controller state. Standalone `tests/run-test` builds the same additional source inside the individual probe. Each fixture still runs in a separate process.

Probes naming `FlexRayController` or `FlexRaySyncMeasurement` keep the full header. The others use a forward declaration. The runner scans the fixture text, so a comment naming either type can cause an extra rebuild. Helpers that need a complete type should include the defining header themselves.

A local debug trial populated a fresh cache with all 69 FlexRay fixtures and then appended a harmless compile-time assertion to `FlexRayController.h`. All 72 runs passed in each batch. On the second build exactly the 24 probes naming controller types missed. The remaining 45 probes hit. The shared controller helper also missed, while the common tester hit. This adds one shared compiler call per extended batch and avoids 45 probe recompilations for this edit.

## Reading the CI summary

The native build table groups fixtures by the first directory below `tests/protocol`, or the suite directory below `tests` for other fixtures. The common tester appears as `shared`. Each probe build contributes its elapsed time from Makefile generation through linking. Worker seconds add parallel intervals, so two three-second builds running together contribute six worker seconds. The native elapsed row remains the measure of time on the workflow's critical path.

A build can compile multiple source files. Cache hits and misses count compiler calls. A direct miss followed by a preprocessed hit counts as one hit. For detail, open `native-compiler.log` in the verification artifact. Each worker's block ends with the fixture path and start and end times. Logs without build markers still contribute to aggregate totals.

## Precompiled header trial

The [experiment](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51645406307) uses one hosted runner per mode with four workers, the same extended INET and the same fixture inputs. Each strategy starts with a separate empty compiler cache, repeats the same selection warm, then adds a harmless compile-time assertion to the controller header and repeats the FlexRay selection. The [compiler wrapper](https://github.com/mgonzalezlopezudc/rodas/blob/c391ca7/tests/compile-trial) only runs on misses. Clang precompiles the matching leading includes once per batch. The control runs the same wrapper without precompilation. The control runs first, so filesystem warming and host variation can affect the measurements.

The [initial run](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51644481296) failed because Clang recorded a temporary fixture directory that disappeared between builds. The repeat uses an absolute include path and a working directory that lasts for the batch. All figures below exclude the failed run.

Keep precompiled headers experimental. The target was a 30% reduction in probe build time after the controller edit in both modes, including header preparation and worker waits. Debug improved by 29.7% and release by 28.0%. Neither cleared the threshold in this single comparison. The warm batches saved less than half a second each.

| Mode | Cache and input | Control worker s | Precompiled worker s | Control elapsed s | Precompiled elapsed s |
| --- | --- | ---: | ---: | ---: | ---: |
| Debug | Cold | 523.90 | 375.79 | 186.94 | 148.37 |
| Debug | Warm | 23.39 | 22.91 | 56.56 | 56.08 |
| Debug | Controller edit | 362.53 | 254.89 | 121.16 | 92.99 |
| Release | Cold | 564.00 | 397.14 | 165.80 | 121.40 |
| Release | Warm | 20.01 | 19.81 | 24.17 | 23.91 |
| Release | Controller edit | 370.45 | 266.59 | 105.97 | 79.59 |

Worker seconds cover fixture builds. Elapsed time also includes the shared tester and simulations. All batches matched the reference fixtures and verified run counts. Each cold batch had 108 misses for 107 probes and the shared tester. Each warm batch hit all 108 calls. After the edit, all 69 FlexRay probes missed and the shared tester hit. The wrapper could reuse leading includes for 105 cold probes and 67 changed probes. Two FlexRay probes had a different include order.

## Remaining simulation costs

Local Google perftools sampling used 10 ms of CPU time per sample, the `c04c60f` model, extended INET tree `a89dc9f`, debug mode, CI NED exclusions and each fixture's normal run selection. All nine fixtures passed. Shares include callees and overlap. The profiler measures the simulator process, excluding compilation and external SUMO CPU time.

| Fixture | Samples | Stack observation |
| --- | ---: | --- |
| AutomotiveEventChainCanvasVisualizer_1 | 2,732 | FlexRay dynamic boundaries 53.5% |
| AutomotiveEventChainCanvasVisualizer_2 | 717 | Oscillator clock scheduling 62.9% |
| Iso11898FaultInjection | 1,708 | CAN frame sampling 50.2% |
| Iso11898XlBerSweep | 1,356 | CAN bitstream construction 39.8% |
| FlexRayLatestValueReception_1 | 544 | Oscillator clock scheduling 48.7% |
| DenmDissemination | 617 | Radio self-message handling 11.2% |
| GeoNetworkingGbc | 680 | Layered protocol message handling 8.8% |
| GeoNetworkingOrientedGbc | 424 | Layered protocol message handling 4.7% |
| SumoItsG5Intersection | 436 | SUMO host creation 17.0% |

The [paired follow-up](model-performance.md#can-sampling-and-flexray-dynamic-slots) measures the effects of reusing clock readings and tracking CAN bit boundaries. The event-chain case took 27.63 s on the warm debug run. Its clock stack accounts for much of the cost even though the fixture is named for the visualizer. The GeoNetworking profiles do not isolate a comparably dominant protocol routine.

## CAN wire-bit copy changes

The array layout and method declarations stay in [CanSignal.msg](../src/rodas/physicallayer/wired/can/CanSignal.msg). The two range copies now live in [CanSignal.cc](../src/rodas/physicallayer/wired/can/CanSignal.cc). Edit that file for changes to how the bits are copied. The generated signal header is still a dependency of 30 CAN probes. Changing the array or method signatures can still require rebuilding them.

The local check started from `bf48325` in extended debug mode with three workers. After warming the compiler cache, all 38 CAN probes hit. Moving the definitions out of the generated header caused 30 misses once. Changing the empty-array check in the implementation from `size == 0` to `!size` and rebuilding RODAS then gave 38 hits and zero misses. The shared tester also hit in all three measured batches. All 38 fixtures passed with 49 verified runs and zero skips per batch. The temporary edit was reverted. The counts measure cache invalidation for an implementation edit. Changes to a signal field have different dependencies.
