# Running RODAS checks

From the repository root, load the [build environments](../README.md#build-on-linux) and run `make check`. The [simulation checks](smoke) run eleven configurations, verify recorded scalar values and require a clear diagnostic for profile 2. They check specific outcomes in the supplied scenarios. These counts do not establish standards conformance.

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

## Extraction results

- The release build passed 24 automotive Python tests and three SUMO building conversion tests.
- All eleven simulation checks passed. The CAN bus recorded 30 frames. The ISO-TP receiver recovered 256 bytes. The stationary vehicle generated three CAMs and the receiver recorded three. In the coupled SUMO scenario the rear vehicle received one DENM hazard warning.
- The four native fixtures above passed in release mode, including all five profile 1 runs. Release execution of assertion-only tests checks compilation and execution only.
- An additional `Domain` run in [the vehicle platform](../examples/automotive/platform) completed and recorded one DENM at the rear vehicle.
- `GeoNetworkingShb.test` failed as a combined fixture. The six profile 1 runs succeeded. Run 6 requests profile 2 and stopped at initialization. See [compatibility](../COMPATIBILITY.md) before selecting other mixed fixtures.

The full native suite, debug build, interactive Qtenv, OSG rendering and IDE integration have not been verified. The historical feature migration test depends on the integrated branch's feature registry.
