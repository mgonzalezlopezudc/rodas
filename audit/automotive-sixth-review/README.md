# Sixth independent review of RODAS tests

**Two stronger checks exposed production defects.** A buffered GeoBroadcast could expire early and ISO-TP could report one reception twice. Both fixes have passing regression tests. The independent review found **94 open claims across 60 of 222 files**. These findings describe limits on what a passing test establishes.

The [change record](dispositions.csv) traces all 69 open items from the [fifth review](../automotive-fifth-review/README.md) to their corrections or standards decisions. The [sixth assessment](assessments.csv) gives each claim a searchable ID, source lines, evidence and a suggested check where needed. The [execution record](runs.csv) separately identifies the final passing run for each file and mode.

## What changed

* **GeoBroadcast expiry** — A routing refresh arrived 32 µs before a packet's 500 ms deadline. Rounding the remaining lifetime down to a wire value in 50 ms units gave zero. [Forwarding](../../src/rodas/networklayer/geonetworking/GeoNetworkingForwarding.cc) now keeps the exact deadline while waiting for a next hop. The wire encoding still applies when the packet leaves the queue. [Runs 13 and 15](../../tests/protocol/itsg5/GeoNetworkingGbc.test) compare expiry with and without that late beacon.
* **ISO-TP reception** — Both INET's layer dispatcher and the [transport handler](../../src/rodas/transportlayer/isotp/IsoTp.cc) emitted `packetReceivedFromLower` for the same packet. The dispatcher now supplies the only notification. Packet delivery stays unchanged. The [transfer fixture](../../tests/protocol/isotp/Iso15765SingleAndMultiFrame.test) counts one grant, follows its identity to the sender and requires the last consecutive frame to arrive before reassembly reaches the application. This matters when several frames are in flight.
* **Test coverage** — The 60 earlier test gaps included missing inputs, counts that stopped at the first event and comparisons compiled out in release. The corrections add a 12-byte CAN FD frame, disturb a transmission before checking the retry, count FlexRay events separately from checking their content and pair SUMO deliveries with blocked paths. Targeted release comparisons now run alongside debug assertions. The migration tests exercise a reduced historical feature registry in a temporary project.
* **Standards evidence** — The [nine decisions](standards.md) distinguish the ISO-TP examples from model-specific padding, timers and addressing. Six questions have evidence in the available ISO preview. The extended address mapping needs additional text. GeoBroadcast distance b and the NGV ACK duration remain explicit model choices because the cited provisions conflict.

## Independent assessment

| Selection | Files | Groups | Supported | Regression | Weak | Faulty regression | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CAN and diagnostics | 43 | 205 | 81 | 86 | 35 | 3 | 0 |
| FlexRay | 82 | 195 | 86 | 98 | 11 | 0 | 0 |
| ISO-TP, LIN, SOME/IP and other modules | 14 | 75 | 30 | 37 | 6 | 0 | 2 |
| Wi-Fi, ITS and GeoNetworking | 28 | 145 | 78 | 59 | 5 | 0 | 3 |
| SUMO | 27 | 95 | 6 | 83 | 3 | 3 | 0 |
| Python | 28 | 185 | 13 | 149 | 16 | 6 | 1 |
| **Total** | **222** | **900** | **294** | **512** | **76** | **12** | **6** |

A supported group links a requirement to a discriminating observation in the selected case. A regression checks model behavior. A weak check can accept a violation of the claim. A faulty regression can miss the model behavior it names. Unresolved groups lack a clear provision or sufficient visibility of a helper. Group boundaries changed since review five. Comparing totals would give a misleading measure of progress.

The [change record](dispositions.csv) numbers the earlier open rows in their original order. Of 60 test corrections, 53 address the earlier counterexample and seven have a related limitation recorded as a bounded correction. For example, matching a warning to the triggering station's CAM reception establishes when it fired. It does not show which vehicle the warning describes. Linked groups can include other claims in the same fixture.

### Where a passing run can still mislead

* **Timing and authorization** — With a 5 ms minimum between consecutive ISO-TP frames, an early second grant arrives before the sender could transmit anyway. Delay the grant past that minimum and check that the sender waits. On Wi-Fi, derive the retry deadline independently of the backoff draw.
* **Observation and causality** — Count completion at both tied CAN senders. Check FlexRay startup confirmation after the whole frame. Require sender activity in the blocked SUMO intersection runs so a silent transmitter cannot stand in for blocked reception.
* **Build and interpreter settings** — Some tests still depend on debug-only `ASSERT` checks. Six Python scripts can lose comparisons under `python3 -O`. Use normal Python. The platform wrapper was outside the static review. A separate `python3 -O examples/automotive/platform/check.py --reuse` check exited with status 2 because [the wrapper](../../python/rodas/automotive/campaign.py) explicitly rejects optimization.
* **Reference questions** — The available ISO-TP text does not establish whether the padding byte is freely selectable. The sixth reviewers also found conflicting DCC-MCO field offsets for single-hop broadcast. Resolve the octet numbering before treating the current offset as a conformance requirement.

## Execution evidence

The [extended framework](../../README.md#extended-framework) used INET base `413f502e0d` with staged tree `279218fd8869d80c66b37e5c1d9b6b886dfa0930`, OMNeT++ 6.5.0 and SUMO 1.25.0. These results apply to that build. The [stock INET results](../../plan/pending/automotive-test-corrections.md) predate the corrections.

| Check | Result |
| --- | --- |
| Native fixtures | 194 passed in each mode with zero skips. Each mode verified 251 positive protocol verdicts and the expected diagnostic for invalid DENM coordinates. |
| Python | 52 unit tests across 11 files. The 17 scenario scripts passed in 33 invocations. The repetition script selects release explicitly. The intersection runs used TraCI. The follow-up included OSG and QuadTree. |
| Platform | All 50 configurations passed in both modes. The summary files matched byte for byte. After matching by configuration, all 1,020 exported scalar rows and 787 vector rows agreed. Only timestamps, process IDs and paths differed. |
| Smoke checks | Both modes passed, including the ISO-TP application byte count and profile 2 delivery. |

The full runs included the GeoBroadcast fix. After removing the duplicate ISO-TP notification, the eight native fixtures referencing ISO-TP and the smoke checks were rerun in both modes. The final counts use those reruns and the final versions of amended fixtures. Unaffected runs retain the original binaries. Release success only covers comparisons active in that build.

### Reproduce the negative controls

Build both modes and their matching protocol libraries as described in the [test guide](../../tests/README.md). Run `python3 audit/automotive-sixth-review/probes.py` from the repository root. Each temporary fixture must fail with its expected diagnostic. The [script](probes.py) removes each temporary copy afterward.

| Deliberate change | What detects it |
| --- | --- |
| Duplicate a FlexRay PHY notification in debug | The whole observation window must contain exactly one notification. |
| Expect the wrong GeoBroadcast angle or brake command byte in release | Each explicit comparison still runs after debug assertions disappear. |
| Expect DLC 10 for 12 CAN FD bytes | The new 12-byte transmission reaches the length check. |
| Exchange two ISO-TP payload bytes | The receiver must preserve segment contents and order. |
| Move a late grant inside the renewed timeout | The timeout case must actually expire. |
| Look up a nonexistent CAN packet identity | An explicit guard rejects the unmatched reception. An exception in a selector would only make that event a nonmatch. |

## Review boundary

Six fresh reviewers examined 222 files without production source, run outcomes, earlier findings or descriptions of the fixes. They used the frozen tests, configuration, helper code and available standards. Review began at `820614b`. Five subsequently amended files received a separate fresh review at `634257c`. A further independent pass replaced the CAN fault-injection assessment after the selector correction at `89c7e1b`. Each file appears only in its final version. The [559 input hashes](inputs.sha256) include 30 INET protocol helper files under `protocol-lib/`. The standards texts are outside the archive.
