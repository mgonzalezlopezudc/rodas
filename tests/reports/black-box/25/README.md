# Signal bits, sidelink scheduling and vehicle profiles

**Four independent black-box reviews cover the changed tests.** The most consequential finding is a difference in feedback timing. RODAS and 5G-LENA selected the same resource sets in four comparisons, but agreed on only two of eight feedback occasions. A missed acknowledgment can trigger another transmission, so matching candidate sets alone cannot establish equal delivery behavior. The [paired records](../../conformance/pc5-paired.csv) retain both results.

This review identifies the working tree after `5ad1ce08` by [input hashes](inputs.sha256). The [review register](../../../quality/reviews.csv) records a separate independent assessment of each test and its [claim rows](../../../quality/claims.csv). The reviewers derived observations and failure conditions from test inputs before examining claims. The execution results below are separate from those source reviews.

## What the tests distinguish

| Test | Observation | Boundary |
| --- | --- | --- |
| [NGV PPDU](../../../protocol/wifi/itsg5/NgvPpdu.test) | Eight runs include a polynomial comparison across all 16,384 input words, serialized signal copies, a one-bit error and a mode mismatch with a valid checksum. | The [high-first choice](../../conformance/clarifications.md#ngv-sig-crc-order--radio-121) matches the u-blox calculation. An authoritative final-edition NGV serial vector is still missing. |
| [PC5](../../../misc/cellular/check_sidelink.py) | Four candidate-set cases, four late selection cases and four feedback cases check resource identities, times and selected packet outcomes. | The [reference probe](../../conformance/pc5-followup.md) compares selection and feedback separately. It supplies no independent outcome for the retained grant or a complete link. |
| [IVIM codec](../../../unit/IvimRoadwork_1.test) | Two complete Pycrate vectors check update and cancellation bytes, decoded values and rejection after changing the message ID, truncating or appending a byte. | The [supported shape](../../conformance/ivim.md) is one eastbound segment and one speed sign. |
| [Vehicle applications](../../../misc/automotive/check_profiles.py) | Eight NM cases compare captures and state sequences. Four SecOC cases compare 36 transmitted commands to independent tags and observe receiver decisions. Two roadwork cases compare accepted advice and active limits on both cars. | [NM and SecOC](../../conformance/autosar.md) use configured layouts and trusted inputs. The roadwork observations stop at the application and cannot identify the encoding by themselves. |

In the standard roadwork case, both cars accepted initial advice, update and cancellation. The eastbound car requested 6.11 and 3.89 m/s before clearing its request. The private control requested 6 and 4 m/s. Whole-km/h encoding accounts for that difference. Neither case recorded an active limit on the westbound car.

## Reading the receiver observations

The [169 release samples](observations.csv) come from a separate run of the 14 application cases. Each row gives the OMNeT++ module, signal, simulation time in seconds and recorded value. An empty mask column means that the experiment has no NM filter. The four additional matching and unmarked controls use the same cluster overrides as the checker, with vector recording alone for the two extra UDP runs.

| Signal | Values |
| --- | --- |
| `nmState`, `udpState` | 0 Bus Sleep, 1 Repeat Message, 2 Normal Operation, 3 Ready Sleep, 4 Prepare Bus Sleep |
| `authenticationResult` | 0 accepted, 1 stale freshness, 2 tag mismatch |
| `brakeSerial` | Command serial reported by the receiver |
| `accepted` | 0 initial or updated advice, 1 cancellation |
| `activeLimit` | Requested speed in m/s, with −1 indicating release |

For example, filter `UdpCluster` to source and listener mask 1. The gateway returns to Repeat Message at 42 ms and the peer follows at 42.00581 ms. Setting the listener mask to 2 leaves the peer in Bus Sleep. The capture checks in the runnable test distinguish a silent peer from one that still transmits despite the reported state.

### Altered observations

The checker rejected seven independent alterations after accepting each original recording. Removing the last sample from the lock state, UDP peer state, brake serial or eastbound speed request failed the corresponding vector comparison. Clearing the first transmitted repeat-request bit in either capture failed the payload comparison. Changing the final tag byte of the first command in `KeyChange` also failed the comparison. These checks used copies of recorded outputs and did not inject faults into a live network.

## Execution

All four checks passed in both extended debug and release. The PC5 checker reported identical summaries across modes. The eight distinct fixtures cited by the eight verified [vehicle assessments](../../conformance/vehicle.md) also passed in extended release. They cover selected ISO-TP, CAN and FlexRay conditions. The assessment itself retains its original source baseline. The four PC5 deadline controls and the 34 scenarios in the existing cellular checker passed in extended release, as did the authentication, management and recovery checkers. The authentication runs reported unused capture and ECU settings inherited from the shared scenario files. The checker reads the source CAN capture and receiver vectors directly.

Use OMNeT++ 6.5.0, the [extended INET build](../../../../README.md#extended-framework) with staged tree `39544ff9c850f9cfde76c44488a152466a370540`, [Simu5G](../../../../integrations/simu5g/README.md), SUMO, OpenSSL 3 and Python with `pycryptodomex==3.24.2`. Build RODAS and its cellular adapter for each mode and activate the repository environment. The two IVIM literals are fixed inputs, so executing the fixture requires no ASN.1 compiler.

```bash
for mode in release debug; do
    MODE="$mode" tests/run-test tests/protocol/wifi/itsg5/NgvPpdu.test tests/unit/IvimRoadwork_1.test
    python3 tests/misc/cellular/check_sidelink.py --mode "$mode"
    python3 tests/misc/automotive/check_profiles.py --mode "$mode"
done
MODE=release tests/run-test \
    tests/protocol/can/{Iso11898AcceptanceFilter,Iso11898FaultInjection,Iso11898FdAckTiming}.test \
    tests/protocol/isotp/{Iso15765FlowControlAndTimers,Iso15765SingleAndMultiFrame}.test \
    tests/unit/{CanBitTiming_1,CanFrameVectors_1,FlexRayFrameCodec_1}.test
python3 tests/misc/cellular/check_window.py --mode release
python3 tests/misc/cellular/check.py --mode release
python3 examples/automotive/authentication/check.py --mode release
python3 examples/automotive/management/check.py
python3 examples/automotive/recovery/check.py
sha256sum -c tests/reports/black-box/25/inputs.sha256
```

The [evidence generator](../../conformance/README.md) produced byte-identical offline and source-verified reports. Separate altered inputs triggered rejection for a duplicate assessment, an unknown status, a verified row without evidence, a verified row with only regression evidence and a mismatched fixture. These controls check traceability. The generator does not infer a conformance verdict from a passing test.
