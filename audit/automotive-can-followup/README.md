# CAN follow-up to the eleventh review

**Three model corrections and six fixtures address the five CAN findings.** The transmitter now checks which stuff bit was overwritten. The receiver can count two errors in one transfer. A bad final frame check can produce both a missing acknowledgment (ACK) at the sender and a cyclic redundancy check (CRC) error at the receiver. The other two findings concern what the fixtures can establish about collisions and error probabilities.

This follow-up covers the [five CAN findings](../automotive-eleventh-review/README.md) only. The seven [standards questions](../automotive-eleventh-review/standards.md) remain open.

## What the tests require

| Finding | Evidence | Limit |
| --- | --- | --- |
| can-NW01 | [Counter polarity](../../tests/protocol/can/Iso11898CounterPolarity.test) flips a verified stuff bit in the serialized frame. During arbitration, a recessive bit read dominant leaves the transmit error counter unchanged. The reverse polarity and a later control-field fault each add eight. | The fixture uses one bidder. The [synthetic marker](../../tests/protocol/can/Iso11898SuspendAndExceptions.test) alone cannot earn the exemption. |
| can-NW02 | The receiver adds one when it detects the error. After six flag bits, a 1.4 µs extension covers the 1.375 µs sample and misses the 1.5 µs sample. Only the earlier sample adds eight. A 1.6 µs extension covers both sample points, and the fixture checks the later one. | A test PHY delays a secondary flag. The bus samples its scheduled dominant interval. The synthetic path checks two transitions at one timestamp. |
| can-NW06 | [Controller decisions](../../tests/protocol/can/Iso11898ControllerDecisions.test) requires identical bids to produce one intact delivery, a peer ACK and separate confirmations. Differing bids cause both senders to abort and drop their own frames. Forcing a matching local echo removes the last detector. Withholding its flag instead preserves detector identity. | The shared bus still cancels divergent bids when neither sender detects a mismatch. This is the model's response to inconsistent inputs. |
| can-NW82 | [Fault injection](../../tests/protocol/can/Iso11898FaultInjection.test) checks the absence of an ACK pulse, recessive samples, sender and receiver flags, error counters, the shared interval and failed delivery on Classical CAN and CAN FD. [Malformed frame retry](../../tests/protocol/can/Iso11898MalformedFrameAck.test) checks the XL overlap, retry timing and confirmation at the end of the frame. All three retries preserve their original bid identities. | Wire validation is central. The indications and interval do not establish independent receiver decoding or electrical drive times. |
| can-101 | The [XL sweep](../../tests/protocol/can/Iso11898XlBerSweep.test) exercises 8,192 transmissions across every payload length per build. It adds 4,718,592 direct sender decisions across four runs, nine rates per run, four lengths and 32,768 trials per cell. | The six-standard-deviation checks constrain fault counts and adjacent decisions. Longer-range dependence or a different law at untested rates could pass. |

The counter rules come from ISO 11898-1:2024, 6.6.17.4 and 8.1.4.2 a)–c). Sections 6.6.5, 6.6.11, 6.6.15 and 6.6.21 govern error flags, ACK, validation and error signalling. The probability model and statistical thresholds are simulation choices. See the [controller examples](../../tests/protocol/can/can-controller-monitoring.md) and [ACK timeline](../../tests/protocol/can/can-classical-ack-timing.md).

## Verification

The [run record](runs.csv) covers 197 native fixtures in each mode with zero skips and 271 positive protocol verdicts. For the six edited fixtures the record uses the final focused reruns, which verified 14 verdicts per mode. Each log digest covers one fixture block starting with its runner header. Both smoke runs and 22 Python tests passed.

Independent reviewers read test sources and references without access to the implementation or run results. They flagged missing retry identity, the fixed sample point and gaps in collision and payload checks. Focused rechecks prompted additional checks for XL confirmation timing and collision detector identity, and consistent timing configuration across the sample comparison.

With OMNeT++ 6.5.0 and extended INET tree `a89dc9f21ee31a6dc6c08a23764506a74545fb8c` built in both modes, source their environments and the RODAS `setenv`. From the repository root run

```bash
mapfile -t fixtures < <(git ls-files 'tests/*.test')
for mode in debug release; do
    MODE=$mode tests/smoke
    MODE=$mode OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials' \
        tests/run-test --jobs 3 --keep-going "${fixtures[@]}"
done
make check-python
python3 audit/automotive-can-followup/controls.py
```

The [16 negative controls](controls.py) change observations, decisions or expected values in temporary fixture copies. All 32 runs failed with their [intended diagnostics](controls.csv) across the two modes. Compilation failure alone cannot satisfy a control.
