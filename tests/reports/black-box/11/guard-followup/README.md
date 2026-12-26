# Preventing early passes in protocol tests

**A CAN controller test passed without reaching its first transmission.** On RODAS `97af954`, a temporary copy of [controller decisions](../../../../protocol/can/Iso11898ControllerDecisions.test) stopped at 100 µs. Run 0 reported PASS in both debug and release. The first bids were due at 1 ms and the concurrent checks ran for 3 ms.

## Why this happened

A `meanwhile` check starts an independent observation window, called a guard. The ordered program can reach its last step while guards are still counting. INET 4.8's `ProtocolTester::enterStep` waits for their timers during normal execution. Its `finish` method evaluates the ordered steps when simulation stops. In a program consisting entirely of guards, the ordered steps are already complete at startup.

The [RODAS tester](../../../../protocol/support/RodasProtocolTester.cc) now fails an undecided test if any guard timer is still pending at finish. Even a satisfied minimum count cannot rule out additional events before the window closes. Untimed checks and the ordered-step rules continue to use INET semantics. The change is local to RODAS test support.

The affected networks now select the RODAS tester explicitly. Each comparison network uses one tester for both clusters. The [passive FlexRay cluster](../../../../networks/flexray/FlexRayPassiveTestNetwork.ned) can also run on its own through a top-level network that supplies the tester.

## Timing corrections

* [ISO-TP addressing](../../../../protocol/isotp/Iso15765CanFdAndAddressing.test) started the reverse 99 ms checks after the first delivery, more than 1 ms into a 100 ms run. Both directions now start counting at time zero. The ordered byte and packet identity checks still follow the two exchanges.
* [FlexRay cold start](../../../../protocol/flexray/FlexRayTtdColdstartAbortLongListen.test) started a 20.204226 ms window after the second collision avoidance symbol. The run ended at 21 ms. Starting the window at time zero retains the absolute interval from 20.180 ms up to, but excluding, 20.204225 ms in which an abort is forbidden.

The [runner](../../../../run-test) also rejects a FAIL alongside a PASS, extra PASS records from another program and verdicts before the first run header. The [runner tests](../../../../runner/test_native_runner.py) exercise these cases independently of the simulator.

## Reproduce the boundary check

With OMNeT++ 6.5.0 and the [extended framework](../../../../../README.md#extended-framework) built in both modes, source their environments and the RODAS `setenv`. From the repository root run

```bash
python3 tests/reports/black-box/11/guard-followup/controls.py
make check-python
```

The [controls](controls.py) change only the simulation time limit in disposable copies of run 0. At 100 µs and 2,999 µs they require the specific unfinished-window diagnostic. At 3,000 µs and 3,001 µs they require one verified pass. OMNeT++ schedules its time-limit event at the lowest priority, so a guard timer due at exactly 3 ms closes first. These checks cover timed concurrent guards. They make no claim about physical bus timing or the [open standards questions](../standards-followup/README.md).

Both builds produced all four expected outcomes using extended INET tree `a89dc9f21ee31a6dc6c08a23764506a74545fb8c`. The 83 Python checks passed, including the runner tests for contradictory verdicts.
