# Running RODAS checks

From the repository root, load the [build environments](../README.md#build-on-linux) and run `make check`. This runs 52 Python tests covering historical feature migration, the automotive helpers, platform study definitions, FlexRay analysis, connected replay and SUMO building conversion. The [simulation checks](smoke) verify scalars in eleven configurations, then run profile 2. Stock INET must produce a clear diagnostic. The extended framework must deliver the warning to the receiver. These counts do not establish standards conformance.

## Native fixtures

Build matching OMNeT++, INET and RODAS modes. Protocol fixtures also need the INET protocol test library. For example, with debug INET already built, run the following commands.

```bash
make -j4 MODE=debug
make -C "$INET_ROOT/tests/protocol/lib" -j4 MODE=debug
MODE=debug tests/run-test tests/unit/BrakeCommand_1.test \
    tests/module/FlexRayBufferRecording_1.test \
    tests/protocol/can/Iso11898AcceptanceFilter.test \
    tests/protocol/wifi/itsg5/ItsG5Profile1.test
```

The runner isolates generated probes for each fixture. It defaults to debug because OMNeT++ removes ASSERT checks in release builds. Use `MODE=release` for a release smoke run.

For a fixture with several runs, use `--runs` to select one run or a contiguous range. With no override the fixture keeps its original selection. For protocol fixtures with a numeric `-r` range in `%extraargs`, the runner verifies every run number in order and one PASS per prepared run. All output expectations still apply. A subset can fail if the fixture requires messages from the omitted runs.

```bash
tests/run-test --runs 0..4 tests/protocol/itsg5/GeoNetworkingShb.test
tests/run-test --runs 0..3 tests/protocol/itsg5/CamCongestionFeedback.test
tests/run-test --runs 0 tests/protocol/itsg5/ItsG5EndToEnd.test
```

For fixtures expecting a `PROTOCOLTEST` pass, the runner checks for one verdict per simulation. A successful simulation exit alone can hide a missed deadline. For example, on stock INET the first five single-hop broadcast runs pass, but run 5 misses the packet drop expected at 51 ms. Run 6 requires profile 2 and stops during initialization. The original extraction report counted the six completed simulations as six passing tests.

The [RODAS protocol tester](protocol/support/RodasProtocolTester.cc) extends the stock tester for fixtures that observe packet signals such as `linFrameReceived` and the OCB retry signal `retryLimitReached`. The unmodified INET protocol tester subscribes to those names as scalar signals and ignores their packet values. The extension forwards those packets to the same matcher. The stock tester still handles standard packet signals and scalar values. The [Vanetza driver](protocol/itsg5/vanetza-interoperability.md) uses the same fixture runner for a bidirectional exchange with an external peer.

## Framework regression checks

The [extended framework](../README.md#extended-framework) provides the OSG classes, junction tracking, OCB, admission and NGV support required for these fixtures. From the RODAS root after building the matching protocol library, run the following in Bash.

```bash
export MODE=release
tests/run-test tests/misc/sumo/Sumo{Road,Traffic,TrafficLight}OsgVisualization.test \
    tests/misc/sumo/SumoPhysicalEnvironment.test \
    tests/module/WireJunctionTransmissionTracking_1.test \
    tests/unit/Ieee80211Ofdm10MHzBandwidth_1.test \
    tests/protocol/wifi/itsg5/*.test \
    tests/protocol/itsg5/{GeoNetworkingShb,GeoNetworkingDccNet,CamCongestionFeedback,ItsG5EndToEnd}.test
RODAS_MODE="$MODE" python3 tests/misc/sumo/check-followup-showcases.py "$(mktemp -d)" --with-osg
```

The selection includes three Wi-Fi controls that already passed on stock INET. The SUMO comparison checks both TraCI and embedded operation with and without the QuadTree cache.

## Scenario checks

The [SUMO instructions](misc/sumo/README.md) cover both backends and the neighbor cache control. The connected, merge and platform architecture checks default to debug. To run the architecture comparison in release mode, use a fresh output directory.

```bash
RODAS_MODE=release python3 examples/automotive/platform/check.py --results "$(mktemp -d)/architecture"
```

The campaign records the selected mode and hashes of the simulator and libraries. The repetition check uses release explicitly. Scripts with a `--debug` option retain their own command-line selection.

## Standalone verification

To run the entire native selection and keep going after a failure, build the release libraries, including INET's protocol test library, and run from the RODAS root.

```bash
git ls-files -z 'tests/*.test' | MODE=release xargs -0 -n1 tests/run-test
```

The command returns a nonzero status if any fixture fails. It keeps all run selections and expectations intact.

With the [extended framework](../README.md#extended-framework), all 194 fixtures passed in both debug and release with zero skips. Each mode verified 256 positive protocol verdicts and the expected diagnostic for invalid DENM coordinates. The SUMO follow-up passed with `--with-osg` and the QuadTree comparison enabled.

The [seventh independent review](../audit/automotive-seventh-review/README.md) separates observed behavior from standards claims. It includes the [run record](../audit/automotive-seventh-review/runs.csv), the [finding register](../audit/automotive-seventh-review/findings.csv) and instructions for running negative controls. Use normal Python for the scenario scripts. Several explicitly reject `-O` because it removes the comparisons.

Before these corrections the stock INET release run passed 177 of 194 native fixtures. The 17 failures cover 12 radio and congestion fixtures, one wire junction check and four fixtures that require an OSG build. All 40 selected debug fixtures passed. See the [automotive test record](../plan/pending/automotive-test-corrections.md) for the selection, failures and limits. The historical migration test now uses a [reduced feature registry](misc/featurestate/features.xml) in a temporary project.
