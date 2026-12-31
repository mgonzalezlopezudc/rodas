# Five automotive communication experiments

A brake command can be late even when it has the highest priority on the
bus. In the [CAN comparison](#5-diagnostics-and-brake-deadlines) a response
already on the wire delayed the brake by 208 µs. The same response waiting
in a queue added no delay. The other four comparisons isolate information
age, command integrity, signal control and Ethernet scheduling.

The [illustrated walkthrough](../../showcases/automotive/communications/doc/index.rst)
pairs the observations with [six packet captures](../../showcases/automotive/communications/doc/media/).
The [targeted review](../../tests/reports/black-box/13/README.md) records
the tested revisions, standards references and limits.

## Running the comparisons

Follow the [Linux setup](../../README.md#build-on-linux). In a shell with
OMNeT++ and the selected INET build available, run from the RODAS root.

```bash
source setenv
make MODE=release -j4
python3 examples/automotive/check_communications.py
```

Append `--phase 1` through `--phase 5` to select one experiment. The
[runner](check_communications.py) prints a new directory under `out/`.
Each configuration has its own log, scalar file (counts and totals) and
vector file (time series in seconds). The final number in each folder name
is the run index. An exception identifies the first failed comparison.
Use the [native fixtures](../../tests/README.md#native-fixtures) for codec,
timer and invalid-input boundaries.

The reviewed runs use RODAS based on `08684f94685b` with the changes
identified in the [input manifest](../../tests/reports/black-box/13/inputs.sha256),
OMNeT++ 6.5.0, extended INET `413f502e0db5`, SUMO 1.25.0, release mode,
OMNeT++ seed set 0 and SUMO seed 42. The wired comparisons (4 and 5) also
run with stock INET 4.8.0 (`d32fbda99f64`). Times and margins below are
single-run observations for these inputs. The [compatibility notes](../../COMPATIBILITY.md#automotive-ethernet)
and [claim inventory](../../tests/quality/claims.csv) delimit the evidence.

## 1. Seeing an unequipped rider

In [Salzburg](../../showcases/wireless/itsg5/salzburg/omnetpp.ini) the car
receives a Collective Perception Message (CPM) over BTP-B port 2009. The
roadside sensor reports the centre of each object relative to its own
position. The car reconstructs the front using length and orientation,
then compares predicted crossing times. It adds the signed measurement
offset to the report time before computing age. For example, −40 ms
places the observation 40 ms before the report.

The [codec](../../src/rodas/applications/its/CpmCodec.cc) implements a
stationary, planar subset of ETSI TS 103 324 V2.1.1 with CDD V2.1.1.
It carries a roadside origin, periodic sensor information and selected
objects. The reported track count can exceed the encoded list length.
Offsets are centimetres east and north, velocity is in cm/s and angles
are tenths of a degree counterclockwise from east. The 40 m range, 100 ms
evaluation period, exact positions by default and switch that hides the
rider are scenario choices. The obstruction does not model ray tracing.
SUMO advances every 50 ms.

| Run through 3.2 s | First actuation (s) | Car upstream at 2.65 s (m) | At 2.95 s (m) |
| --- | ---: | ---: | ---: |
| Unwarned | None | 1.076 | −0.343 |
| D2D, rider VAM | 0.952146 | 6.513 | 6.513 |
| Onboard, ideal roadside DENM | 0.902146 | 6.750 | 6.750 |
| MatchedDenm, sensor-based DENM | 0.902146 | 6.750 | 6.750 |
| Cpm | 1.102146 | 5.804 | 5.804 |
| MatchedBlocked | None | 1.076 | −0.343 |

The samples bracket the rider's passage from front to rear. Negative
distance means the car front has passed the crossing. In `Cpm` a 67-byte
facilities payload left the service at 1.1 s. The roadside radio entered
the transmitting state at the same simulation time. The 149-byte MAC
frame finished at 1.100248 s, the car detected risk about 20 ns later
and the brake acted at 1.102146 s. The capture records frame completion. The DENM comparison also changes the predictor.
In the 1.6 s controls, `CpmLoss` moves the receiver off channel and
`CpmBlocked` hides the rider while the sensor continues reporting.
Neither produces a command. At a fixed decision time of 1.35 s the car
accepts a 250 ms observation and rejects one aged 251 ms.

To inspect the roadside capture independently, start in the RODAS root.

```bash
mkdir -p out/cpm
(cd showcases/wireless/itsg5/salzburg && rodas --release -u Cmdenv -c CpmCapture -r 0 --sim-time-limit=1.6s --result-dir="$RODAS_ROOT/out/cpm")
tshark -n -r - -V <out/cpm/roadside.pcap
```

Wireshark 4.6.4 with default preferences decoded all six CPMs. The first
contains IDs 2, 3 and 5. Pycrate reproduced all six payloads byte for byte
with the adapted schemas described [below](#independent-wire-examples).
The list length occupies three bits. The final constraint on
`ConstraintWrappedCpmContainers` removes the base list's extension bit
under [ITU-T X.691 (2021) §10.3.20](https://www.itu.int/rec/dologin_pub.asp?id=T-REC-X.691-202102-I%21%21PDF-E&lang=e&type=items#page=16).
The generator preserves that effect before removing constraints that
Pycrate cannot parse.

## 2. Detecting a damaged brake command

The [platform](platform/omnetpp.ini) sends two scripted warnings with
congestion control disabled. SUMO steps every 100 ms. Over 180 ms,
`DomainFd` carries an eight-byte snapshot. `Protected` adds a three-byte
AUTOSAR E2E Profile 5 header and one reserved zero byte to fit CAN FD's
12-byte length. The gateway copies the unit to static FlexRay slot 3.
Only the endpoints compute or check the protection with Data ID `0x1234`.
The total CAN data phase rose from 983 to 1,138.5 µs including stuffing.
Intermission was 54 µs in each run. Static slot duration stayed fixed.

After serial 3 cancels the startup warning at 122.146075 ms, the gateway
flips the low bit of byte 10 in serial 4. Both receivers see a CRC error.
At 127.146075 ms `Bypass` applies 4.4 m/s², `Fault` run 0 rejects that
command and intact `Protected` applies 4.5 m/s². Serial 8 is accepted after
recovery. Runs 1–3 repeat, drop and reorder a unit. The separate
[expiry fixture](../../tests/misc/sumo/ProtectedBrakeExpiry.test) shows
why rejection matters even without a new application. An intact cancellation
releases at 1,000 ms and its corrupted counterpart leaves the previous
command active until expiry at 1,500 ms.

Read `profileResult` as OK, OK with loss, repeated, wrong sequence,
error and no new data (0–5). `receiverState` records no data, initializing,
valid and invalid (0–3). RODAS requires two consecutive good results for
startup or recovery and two bad results for loss of validity. This fixed
policy is separate from the [R24-11 profile vectors](../../tests/unit/E2eProtection_1.test)
for Profiles 1, 4 and 5. No-new-data checks are explicit calls in the
fixture. The brake receiver checks arrivals and enforces expiry separately.

## 3. Competing ambulances

The [corridor configurations](../../showcases/wireless/itsg5/sumo/intersection.ini)
use ETSI TS 103 301 V2.3.1 Signal Request and Signal Status messages
(SREM and SSEM) on BTP-B ports 2007 and 2008. Each controller publishes
its own map and omits uncertain phase timing. The two configured requesters
use mapped lanes and scripted arrival estimates. Earliest arrival wins,
then lowest station ID. These rules and the minimum green are local policy.

In `Requests` the first controller receives station 501 then 502 in one
decision interval. The first matching replies arrive 4.224 and 3.224 ms
after submission. The first is still processing. The second rejects the
side-road request. At 1.2 s the manager submits the phase change. The
1.3 s snapshot shows yellow and the eastbound grant arrives at 1.305224 s.
The 3.3 s snapshot shows green. The controller polls 5 ms after each
100 ms SUMO boundary. Use snapshot timestamps for clearance.

Reversing the arrivals or tying the estimates retains 501. Starting on
the opposite green in `RequestSide` produces `rG → ry → Gr` instead of
`Gr → yr → rG`. Cancellation and update invalidate queued changes.
`RequestNatural` runs 18 s to catch a natural change before submission.
`RequestLost` suppresses the first controller's final answer and
`RequestOneMap` removes the downstream map. The other checks stop at 5 s.

In `AdviceWithdrawn` the vehicle approaching from the west reports a 9 s phase end
and a 3.86 m/s cap just before 2 s. The next red observation arrives
at 2.000192 s without a timing bound. Both the bound and speed advice
change to −1 while phase 3 remains visible. This separate approach uses
received timing. `RequestCapture` writes `request.pcap` at station 501
and `priority.pcap` at the first roadside unit.

For the longer comparison, run the three policies with the same four
departures and 45 s cutoff.

```bash
(cd showcases/wireless/itsg5/sumo && for policy in DemandFixed DemandCam DemandRequests
do
    rodas --release -u Cmdenv -f intersection.ini -c "$policy" -r 0 --result-dir="$RODAS_ROOT/out/$policy" >"$RODAS_ROOT/out/$policy.log"
done)
```

| Policy | Eastbound passages (s) | Eastbound arrival (s) | Side passage (s) | Side arrival (s) | Ordinary cars stopped (s each) |
| --- | --- | ---: | ---: | ---: | --- |
| Fixed | 17.9, 25.0 | 35.6 | 8.6 | 22.1 | 0, 0 |
| CAM | 3.9, 9.9 | 20.5 | 23.3 | 37.3 | 13.5, 13.5 |
| Requests | 3.9, 10.0 | 20.6 | 23.4 | 37.4 | 13.6, 14.7 |

Passage is the first `SUMO sample` with front x ≥ 94.4 or 154.4 m
eastbound, or y ≤ 105.6 m southbound. Stopped time counts samples below
0.1 m/s times 100 ms. All four vehicles finished. The side ambulance
already had green when it requested service but reached the stop line
only after green returned at 20.3 s.

```mermaid
gantt
    title First intersection in DemandRequests (seconds)
    dateFormat x
    axisFormat %S
    section Eastbound 501
    Request                 :milestone, 401, 0ms
    Submit phase            :milestone, 1200, 0ms
    Grant received          :milestone, 1305, 0ms
    Green to passage        :3300, 600ms
    section Side road 502
    Green at request        :402, 898ms
    Rejection received      :milestone, 405, 0ms
    Red until next green    :3300, 17000ms
    Green to passage        :20300, 3100ms
```

## 4. Wheel speed on a shared Ethernet link

The [service runs](someip/events.ini) exercise a bounded AUTOSAR R22-11
SOME/IP notification and Service Discovery model. A client sees a cyclic
Offer on UDP 30490, subscribes to event group 1 and waits for the
acknowledgement. The provider sends event `0x8001` of service `0x1234`.
A discovery datagram can carry
up to 16 entries and 16 IPv4 UDP options. Each supported entry references
at most one option in its first run. The TCP control uses a configured peer. The original echo service remains
available separately.

In 2.5 s, unicast UDP, multicast UDP, TCP and segmented UDP each delivered
248 samples. The speed is fixed at 12.5 m/s. Corrupting every telemetry
unit or withholding all subscription acknowledgements gave zero accepted
samples. Dropping the first renewal acknowledgement raised the subscribe
count from seven to eight. In `RetryLimit`, withholding all acknowledgements
and moving the next Offer outside the run isolates the retry policy. The client
sends at 10.00885, 60.00885 and 110.00885 ms. The provider reports a
subscriber at the first 109 samples and none at the remaining 139. The
client accepts no samples. In `TwoClients` and `TwoMulticast` the second
client missed samples 100–159 and resumed at 160. The first client
accepted all 248. Application acceptance can cease while multicast
frames still cross the link.

For `Telemetry`, RODAS applies R24-11 E2E Profile 4 to the final eight
bytes of the SOME/IP header and 3,000 bytes of data. The 12-byte
protection header brings the protected length to 3,020 bytes. The
transport splits the payload into 1,392, 1,392 and 228 bytes. Check
the CRC after reassembly with the segment headers removed. This run
checks profile results directly. The brake recovery policy belongs to
phase 2.

### Following a command

[ZonalNetwork](diagnostics/ZonalNetwork.ned) connects the provider and
two competing sources to the zone switch. The central client behind the
backbone switch sends one command 200 µs after each accepted sample.
[The configuration](diagnostics/zonal.ini) sets 100 Mbit/s links and the
following application payloads.

| Traffic | Size and release | Destination | Treatment |
| --- | --- | --- | --- |
| Camera | 1,200 B every 200 µs | UDP 1000 | Ordinary traffic, queue 0 in Scheduled |
| Radar | 300 B every 1 ms | UDP 1001 | Ordinary traffic, queue 0 in Scheduled |
| Wheel | 26 B from 25 ms every 10 ms | UDP 30502 | PCP 4 maps to queue 1 in Scheduled |
| Command | 8 B per accepted sample | UDP 30503, optionally CAN ID `0x100` | 2 ms from sampling through actuation |
| Diagnostics | One new read 5 ms after completion | TCP 13400, CAN `0x7e0/0x7e8` | SharedShort or SharedLong |
| Door | 4 B per 10 ms LIN slot | Edge controller | 1.5 ms background job per valid frame in EdgeLin |

Each 150 ms run in the table delivered samples 1–13 once and met the
2 ms deadline. The runner compares the full ID sequence so a missing command
cannot improve the reported maximum unnoticed. To run additional controls,
use `rodas --release -u Cmdenv -f zonal.ini -c EdgeLin -r 0` in
`examples/automotive/diagnostics`, substituting the configuration name.

| Configuration | Maximum sample-to-actuation delay (µs) |
| --- | ---: |
| Zonal, ordinary Ethernet | 325.90 |
| Scheduled, ideal clock | 1,130.33 |
| Synchronized, gPTP clock | 1,130.33 |
| OffsetClock, local cycle 100 µs ahead | 1,030.33 |
| Replication | 325.90 |
| Control, Ethernet then CAN | 567.90 |
| SharedShort, SharedLong | 707.26, 759.58 |
| Edge, EdgeLin, with nonpreemptive CPU | 667.90, 1,217.00 |

The wheel waits for the last 100 µs of each 1 ms cycle in `Scheduled`.
The other queue has the first 900 µs. A gate can increase latency for
these release times. In the separate `LateWindow` control, the wheel queue
opens for the last 100 µs of each 2.5 ms cycle. All 13 samples miss the
deadline. The maximum delay is 2,412.90 µs at the subscriber and 2,630.33 µs
at the actuator. See the [result plot](../../showcases/automotive/communications/doc/media/deadlines.svg).
`OffsetClock` sets both local clock time and gate
offset because INET schedules the first interval relative to startup.
In `EdgeLin` 15 completed LIN frames compete with 13 commands at the CPU.

In the 27 ms guard experiment, a 9,968-bit frame plus 64 bits downstream
and 960 ns of interframe gap occupies 101.28 µs. At 25.798720 ms it
fits exactly and the wheel starts at 25.900000 ms. One picosecond
later the guard defers the camera until 26 ms. With the guard off
the wheel starts one picosecond late. Compare both queue departures
and PHY transmission starts.

`Replication` splits one numbered stream onto VLANs 1 and 2. At 80 ms
one link fails between samples. The backbone merger sees two 432-bit
inputs in each of the first six sample windows and one in each remaining
window. It emits one per window. The check associates merger events by
size and time. Only the application checks sample IDs. Inspect
`secondary.pcap` in the result directory for traffic on the failed path.

## 5. Diagnostics and brake deadlines

Run [the diagnostics configurations](diagnostics/omnetpp.ini) for 350 ms.
The tester discovers the vehicle over UDP, activates one TCP connection
and requests DID `0xf190`, the vehicle identifier. The gateway acknowledges
local acceptance. The CAN adapter separately submits the three UDS bytes
`22 f1 90`. A response must still reach the tester.

| Scenario | Observation |
| --- | --- |
| DirectCan, DirectIp, Routed | Same 20 bytes, `62 f1 90` followed by ASCII `RODAS000000000001` |
| Routed | Positive acknowledgement after 14.82 µs, complete response after 2.18234 ms |
| Slow | The ECU schedules a pending response at 45 ms and the final reply at 90 ms |
| UnknownRoute, Excluded, Refused | Negative acknowledgements 3, 6 and 8 respectively, no response record |
| LostFlowControl | One positive acknowledgement, one transport failure at each end, one tester timeout, no record |
| Reconnect | The ECU prepares value 42. A new read is refused while the old reply drains. A fresh read returns 43. Only 43 reaches the tester |

RODAS uses normal addressing, Classical CAN at 500 kbit/s, eight-byte
frames padded with `cc` and one physical route. For the identifier,
the First Frame carries six bytes and two Consecutive Frames carry seven
each. One Flow Control frame grants the whole transfer. `Block` reads
a 128-byte value with four frames per block and a 1 ms separation time.
In `Block` the adapter sends six frames to CAN, consistent with one request
and five Flow Control frames for 18 Consecutive Frames. The adapter receives
local transmission confirmations. In `LostFlowControl`
the ECU ignores the transmitted grant. The 25 ms wait for Flow Control
starts at First Frame confirmation. The adapter waits 30 ms from grant
confirmation for a Consecutive Frame. The resulting failures occur at
36.50315 and 41.74115 ms of simulation time.

The application uses a 70 ms initial wait from request submission and
5,100 ms from a matching pending response. The IP client checks complete messages. On
direct CAN, a response start stops the initial timer and ISO-TP then
bounds reassembly. In `LongCan` a response starts inside 5 ms, yet its
complete payload takes 22.786 ms. In `LateRead` the 10 ms deadline
expires before the ECU starts its reply. The gateway route timer is 200 ms, TCP inactivity is
2 s and the ECU checks its 5 s session inactivity on the next request.
In `BeforeActivation`, a diagnostic message and an activation request
share a TCP write. The gateway skips the first message and accepts the
next. `BadVersion` corrupts the inverse version and receives header
negative acknowledgement 0. `RetryRead` refuses one request with code
8 and completes the next on the same connection.

The [transaction fixture](../../tests/unit/DiagnosticWire_1.test) also
covers session control, TesterPresent and restricted reads. These are
simplified application timers. A complete-message deadline can include
segmentation delay.

### Isolating Ethernet and CAN contention

From the RODAS root, run `bash examples/automotive/diagnostics/replay.sh`.
It records both ends of each diagnostic link at the output queues and
writes `releases.txt` under each of `Short` and `Long`. Each row contains
simulation time in seconds, node, CAN ID (zero for Ethernet) and either
the CAN bytes or Ethernet frame length. The two replays retain the
control path. UDP packets reproduce the Ethernet lengths and release
times. CAN frames retain their IDs and bytes for arbitration and bit
stuffing. Replay has no diagnostic feedback.

| 150 ms workload | Ethernet frames | CAN frames | Maximum brake queueing (µs) | Maximum delay with both links (µs) | Ethernet alone (µs) | CAN alone (µs) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Short | 67 | 40 | 141.36 | 707.26 | 567.90 | 707.26 |
| Long | 21 | 120 | 193.68 | 759.58 | 567.90 | 759.58 |

The CAN-only replay reproduces the maximum in both cases. This result
depends on the chosen phase of the traffic. For example, the first two
Flow Control frames in the long trace arrive at the adapter's output
queue at 21.69142 and 25.85542 ms. Both start with `30 04 01`, granting
four frames with 1 ms separation. In separate long runs, removing the
block limit leaves the maximum at 759.58 µs, removing the separation
reduces it to 675.42 µs and lowering brake priority to ID `0x7f0` raises
it to 1,229.58 µs. See `SharedUnlimited`, `SharedZeroGap` and
`SharedLowPriority` in [zonal.ini](diagnostics/zonal.ini).

### When priority helps

The 15 ms arbitration runs start an unrelated frame at 11.150 ms.
In `Occupied` the queued identifier response first wins at 11.376 ms.
The brake sender uses a lower CAN ID. In the matched controls a longer
ECU service time moves the response outside the observation interval.

| Brake release | Delivery without response | With response | Extra delay | Misses at 400 µs |
| --- | ---: | ---: | ---: | ---: |
| Before, 11.300 ms | 294 µs | 294 µs | 0 µs | 0 |
| After, 11.400 ms | 218 µs | 426 µs | 208 µs | 1 |

In `Before` both contend at 11.376 ms and the brake wins. In `After`
the brake waits until 11.608 ms and reaches the sink at 11.826 ms.
`AtDeadline` sets the deadline to 426 µs and counts this delivery as
on time. The separate shared-network experiment above uses 2 ms and
did not produce a new miss.

The diagnostic basis is AUTOSAR Classic R24-11 DCM sections 7.2.4 and 7.4.2,
DoIP sections 7.3 and 7.5.1 and CanTp sections 7.2–7.3. See the [confirmation
fixture](../../tests/protocol/isotp/DiagnosticConfirmations.test) for
specific modeled requirements. The single route, one tester, local
values and recovery policy limit the results. No ISO conformance is
claimed for ISO 13400-2, 14229-1/-2/-3/-5 or 15765-2.

## Independent wire examples

These optional generators do not depend on the RODAS codecs. Start
in the RODAS root with the indexed ASN.1 files in `../rodas-standards/source/etsi`.
The generator adapts syntax for Pycrate and drops `WITH COMPONENT(S)`
restrictions for these fixed examples. It cannot certify arbitrary inputs.
The two families use separate compilations because CPM needs CDD V2.1.1
and the signal messages need CDD V2.4.1.

```bash
python3 -m venv out/peers
out/peers/bin/pip install pycrate==0.8.1 autosar-e2e==1.0.0 udsoncan==1.26.1 doipclient==1.3.0
out/peers/bin/python examples/automotive/wire_vectors.py cpm ../rodas-standards/source/etsi
out/peers/bin/python examples/automotive/wire_vectors.py signals ../rodas-standards/source/etsi
unshare -Urn sh -c 'ip link add vcan0 type vcan && ip link set vcan0 up && out/peers/bin/python examples/automotive/diagnostics/peers.py'
```

With the capture from phase 1, run the following to print the payload
length, byte-for-byte re-encoding result and container IDs for each CPM.

```bash
out/peers/bin/python examples/automotive/wire_vectors.py cpm ../rodas-standards/source/etsi --capture out/cpm/roadside.pcap
```

The network namespace command needs Linux user and network namespaces, virtual CAN and
kernel ISO-TP. [The peer script](diagnostics/peers.py) packs DoIP messages
and exchanges UDS through two local ISO-TP sockets. The raw CAN trace
has the following **unpadded** data. Compare the significant bytes with
the padded simulation, excluding fill bytes.

```text
7e0 0322f190
7e8 101462f190524f44
7e0 300000
7e8 2141533030303030
7e8 2230303030303031
```

For an independent Profile 4 example, run the following in the same
environment. The first 20 bytes are `00010002010102000bcc00000a0b0c0d11841a25`.
This synthetic all-zero telemetry record uses a different Request ID
from the live wheel samples.

```python
import e2e
unit = bytearray.fromhex("0001000201010200") + bytearray(3012)
e2e.p04.e2e_p04_protect(unit, 0x0a0b0c0d, offset=8, increment_counter=False)
print(unit[:20].hex())
```

The comparisons establish agreement on selected bytes. They do not
establish live interoperability between RODAS and these peers.
