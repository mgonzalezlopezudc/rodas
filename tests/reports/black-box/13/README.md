# Automotive communications review

**All 24 selected native fixtures passed in debug and release.** The five
release comparisons passed in 76 runs with extended INET. The 49 wired
runs repeated on stock INET produced the same comparison output after
excluding result paths. The most consequential diagnostic finding was
that a response to a different request could free a quarantined route.
The gateway now waits for a matching final response.

This targeted review covers the working snapshot based on
`08684f94685b12b5f2a9eaecc40665ef2e1a874e` on 26 December 2026.
[Input hashes](inputs.sha256) identify the final files relative to the
repository root. [Reference hashes](references.sha256) use the same
base and the sibling `inet-standards` corpus. The
[original plan](../../../../plan/done/automotive-communications.md)
lists the intended experiments. The
[experiment guide](../../../../examples/automotive/communications.md)
gives the configurations and interpretation.

## Black-box evidence

Six independent reviewers each derived observations and failure conditions
from one test file and its permitted inputs before comparing the claims.
They accepted 37 claims at their recorded scope. The
[review records](../../../quality/reviews.csv) identify each test and
claim fingerprint. The five native fixtures throw on a failed check even
with assertions disabled. The comparison script uses explicit exceptions.
The source audit and executions below were separate from those reviews.

| Reviewed input | Distinguishing observation | What could still pass |
| --- | --- | --- |
| [CPM, 4 claims](../../../unit/CpmCodec_1.test#L29-L110) | A future observation followed by a valid one must leave the valid sample usable. Distinct senders and objects can share a timestamp. The 999 ms case passes and 1,000 ms fails. | The fixture uses its own decoder for the eight generated segments. A single cyclist with an explicit refresh flag cannot establish group scheduling. |
| [E2E, 5](../../../unit/E2eProtection_1.test#L14-L78) | Three counter-zero examples match all published bytes. Two silent checks invalidate a running Profile 5 receiver. Counters 5 and 6 restore validity. Damaged 7 must leave intact 7 usable. | Rollover uses the stream's own modulus. The explicit empty checks do not establish periodic scheduling at a real actuator. |
| [Priority, 3](../../../unit/SignalPriority_1.test#L21-L75) | The same grant matches at 61,100 ms and fails at 66,000 ms. An older echoed version, other controller, other intersection or pre-request time must fail. | The helper receives the cancellation flag directly. The round trip for two requesters shares a codec. |
| [SOME/IP, 6](../../../unit/SomeIpTransport_1.test#L17-L150) | Three interleaved addresses isolate a malformed segment, a replacement byte and a session change. The restarted session must complete despite nonzero reserved bits and retain the new byte at offset 1,391. | The 16 new bytes after the overlap are zero. A faulty copy leaving that region zero-filled could pass. Other ports and client IDs are untested by this case. |
| [Diagnostics, 4](../../../unit/DiagnosticWire_1.test#L13-L91) | A short VIN and a final response for another service or identifier leave the disconnected route busy. A full matching VIN drains it without forwarding. | The direct calls use supplied millisecond values. Socket identity and concurrent testers are outside this fixture. |
| [Comparisons, 15](../../../../examples/automotive/check_communications.py#L63-L343) | The 2.5 s retry case requires three TTL-1 sends spaced 50 ms apart and zero accepted samples. The late schedule requires matching IDs at three stages and all 13 late flags. | The retry case does not vary the retry limit. A transmitter start coinciding with a queue departure does not independently identify the transmitted frame. |

## Source audit and corrections

1. **Collective perception.** ETSI TS 103 324 V2.1.1 §§6.1.2, 7.1.8.2
   and 7.1.8.6 and Annex F distinguish object age, report time and
   identifier retention. The sender already reserved IDs for 60 s. The
   [receiver](../../../../src/rodas/applications/its/CpmCodec.cc#L277)
   now retains each measurement clock for 60 s instead of 59 s and filters
   observations before emitting object age. The 1 s report lifetime and
   the 250 ms decision limit remain independent model checks.
2. **End-to-end protection.** AUTOSAR FO E2E R24-11 Tables 6.6, 6.21
   and 6.27 anchor the three serialized examples. The
   [layout validator](../../../../src/rodas/applications/automotive/e2e/Protection.cc#L7)
   now rejects unknown profiles before computing a header location.
   The two-sample recovery rule belongs to RODAS. The
   [brake comparison](../../../../examples/automotive/check_communications.py#L92-L118)
   checks serial 4 on both sides of the gateway. The damaged paths carry
   the same changed byte and differ in actuator acceptance.
3. **Signal priority.** ETSI TS 103 301 V2.3.1 §8.4 and Table 18 provide
   the request identity and response target. RODAS measures the first
   matching reply separately from a grant. The
   [matcher](../../../../src/rodas/applications/its/SignalPriority.cc#L6)
   binds the controller, movement, request version, timestamp and revision.
   Encoding now enforces the same duration interval as decoding, 1–59,999 ms.
   The [controller](../../../../src/rodas/applications/its/SignalPriorityService.cc#L192)
   prevents late updates to expired movements, retires keys 10 s after expiry
   and removes expired entries from repeated broadcasts. The reordering
   interval, arbitration rule and range of durations are profile choices.
4. **SOME/IP and Ethernet.** AUTOSAR FO SOME/IP R22-11
   `PRS_SOMEIP_00726` requires the receiver to ignore reserved flags.
   Requirements 00740–00754 cover buffers, sessions, gaps and overlaps.
   The [assembler](../../../../src/rodas/applications/someip/SomeIpTransport.cc#L156)
   now ignores the reserved bits and cancels an invalid length or offset
   only for the matching incomplete message. Cancellation on a malformed
   nonfinal length is the selected error policy. The retry comparison
   covers one missing-acknowledgement case of SD R22-11 requirement 00808.
   IEEE 802.1Q-2022 §8.6.8.4 supplies the bridge gate mechanism.
   The [role mapping](../../../../COMPATIBILITY.md#automotive-ethernet)
   distinguishes it from end-station scheduling under 802.1DC-2024 §7.2.4.
   Frame replication is separate from the 802.1DG-2025 profile (§C.9).
5. **Diagnostics.** AUTOSAR CP R24-11 DCM §§7.2.4.9 and 7.4.2.6,
   DoIP requirements 00130–00131 and CanTp requirements 00312–00316
   cover pending responses, closed sockets and transport timers.
   [Client and router](../../../../src/rodas/applications/automotive/diagnostics/Diagnostics.cc#L60)
   now share service, identifier and length checks. Direct CAN cancels
   the outstanding deadline when a complete unrelated payload terminates
   the attempt. The one-route quarantine, fixed record lengths and
   recovery rules are local policy. Identical replies on CAN cannot name
   their original socket. No ISO claim follows for 13400-2, 14229-1,
   14229-2, 14229-3, 14229-5 or 15765-2.

## Execution and negative controls

The [native list](native.txt) records the 24 files. Use OMNeT++ 6.5.0
(`ccd51e11a4ab`), extended INET `413f502e0db5` with staged tree
`a89dc9f21ee3`, SUMO 1.25.0 and the Linux setup in the
[build guide](../../../../README.md#build-on-linux). Stock INET 4.8.0
uses `d32fbda99f64`. The scenario runs use seed set 0 and SUMO seed 42.
The Salzburg traffic step is 50 ms. The platform and corridor use 100 ms.

```bash
source setenv
mapfile -t fixtures < tests/reports/black-box/13/native.txt
for mode in debug release; do
    make MODE="$mode" -j4
    MODE="$mode" tests/run-test --jobs 2 --keep-going "${fixtures[@]}"
done
make check MODE=release
python3 examples/automotive/check_communications.py
```

The local release check passed 106 Python tests, three feature migration
tests and 12 smoke scenarios. The release step extracted from the
[workflow](../../../../.github/workflows/verification.yml#L311) ran
phases 1–5 separately with extended INET and 4–5 with stock INET.
The [recorded outputs](comparisons.txt) omit temporary paths. Each line
describes one or more observations. The phases ran 10, 7, 10, 29 and 20
configurations or run indices respectively. This is local execution of the
workflow commands. Hosted execution remains to be verified.

Each native control changed a copy in an isolated directory. Both builds
failed all five copies. Debug stopped at the assertion and release
reported the named check. Each scenario control changed a single saved
observation in memory after loading the original log and vectors. The
baseline passed before each replay failed.

| Phase | Native change and failing release check | Rejected change to a recorded comparison |
| --- | --- | --- |
| 1 | Advance the accepted 999 ms report to age 1,000 ms. `report lifetime` fails. | Set the CPM brake-command count to zero. |
| 2 | Expect a repeated counter after the damaged 7. `check window` fails. | Change the intact actuation from 4.5 to 4.4 m/s². |
| 3 | Move a pre-request status to exact request time. `before request` fails. | Replace grant code 4 by 40 in the request log. |
| 4 | Undo the expected replacement at offset 1,391. `new session with overlap and reserved bits` fails. | Move wheel queue departures by 1 ps in `GuardLate`. |
| 5 | Shorten the draining VIN response from 20 bytes to 19. `drain` fails. | Attribute the tester reply in `Reconnect` to the gateway. |

After the final broadcast refresh adjustment, the ten priority runs
reproduced the same comparison output. The priority, traffic light control
and intersection fixtures passed again in both modes. In an additional
`RequestCapture` run, set both request times to 4,800 ms, the two
arrival parameters for vehicles 0 and 3 to 100 ms and 8 s, and stop at
6 s. The deliberately old estimate puts the first expiry at 5.1 s.
Controller frames at 4.805224 and 5.005224 s carried both rejections.
Starting at 5.105200 s, five broadcasts contained only station 502.
This exercises expiry while another entry still has repeats pending.

## Packet evidence and limits

The [walkthrough](../../../../showcases/automotive/communications/doc/index.rst)
links six captures. Wireshark 4.6.4 decoded six CPMs, two signal requests
and ten status broadcasts. Pycrate 0.8.1 re-encoded all six CPM payloads
byte for byte with the [adapted schemas](../../../../examples/automotive/wire_vectors.py).
The one-request and one-status reference vectors also matched. The secondary
Ethernet path carried six VLAN 2 frames before the cut.

In the routed diagnostic capture, doipclient 1.3.0 decoded seven DoIP
messages and reproduced their payloads. For the vehicle announcement,
reconstruct the message from its public fields before packing because
the unpacker stores the VIN as bytes and the packer expects a string.
udsoncan 1.26.1 decoded `RODAS000000000001` from frame 10. The separate
[virtual CAN exchange](../../../../examples/automotive/diagnostics/peers.py)
returned the same 20 UDS bytes with one Flow Control frame. This was
offline packet decoding and an independent Linux socket exchange.
No external tester was connected live to the simulator.

The evidence does not establish a general latency bound, full IEEE
station qualification or all of the design's proposed observations.
In particular, checking the subscriber count does not prove that the
provider stopped sending packets to each expired endpoint. Testing a
configured clock offset does not measure synchronization recovery.
