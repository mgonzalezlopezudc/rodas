# Eleventh independent review of RODAS tests

**Five CAN claims still need stronger evidence. Seven standards questions remain open.** The review covered 943 claims in 229 files. Of the 24 findings from [review ten](../automotive-tenth-review/README.md), 16 now have direct evidence within the stated scope, one improved but remains too broad, and seven still need authoritative text. Reviewers identified four more open CAN claims. The [finding register](findings.csv) also records 17 gaps corrected during this review.

Use the [claim table](assessments.csv) for the source lines, expected behavior, evidence and next check. The [run record](runs.csv) lists results and log digests. The [standards notes](standards.md) separate model assumptions from requirements.

## What still needs work

| Claim | What could pass today | Next check |
| --- | --- | --- |
| can-NW82 | A receiver rejects a Classical frame with a bad CRC. The sender could fail to react to the missing acknowledgment on that same frame. | Observe the sender sample at 1.2015 ms, its flag at 1.202 ms, the receiver flag at 1.204 ms and the shared delimiter on the same link. |
| can-NW01 | The transmitter could exempt every arbitration stuff error from the error counter increment. | Drive both stuff-bit polarities and reverse the sampled levels separately. Observe the transmitter error counter. |
| can-NW02 | A synthetic marker selects a receiver increment of eight. The initial increment could be lost when a second condition follows. | Trigger a receiver error, then sample dominant immediately after its flag. Track each counter transition. |
| can-NW06 | Different wire images cause a central abort even when both transmitters report matching local samples. | Distinguish the bus decision from controller detection. Compare with identical wire images and trace both outcomes. |
| can-101 | All sampled bit error rates could behave correctly while another rate uses a different law. | Evaluate rates beyond the current grid and successive-trial dependence. Keep the claim limited to the tested domain. |

The first four items involve what the CAN model can expose. The [implementation notes](standards.md#can-model-boundaries) explain the missing observations. The seven reference questions concern ISO-TP address placement and padding, two GeoNetworking field mappings, the exact one-hour TimeMark, ACK Duration/ID and NGV signaling CRC bit order.

## What the tests now distinguish

**CAN.** The [controller fixture](../../tests/protocol/can/Iso11898ControllerDecisions.test) changes one physical-layer input or flag decision at a time. For example, changing A's first identifier sample changes which transmitter withdraws and which frame its peer receives. The [monitoring notes](../../tests/protocol/can/can-controller-monitoring.md) describe all seven links. Five CAN PHY methods are now virtual for these interventions. Rebuild dependent binaries. Bus scheduling stays centralized.

The [XL sweep](../../tests/protocol/can/Iso11898XlBerSweep.test) exercises all 2,048 payload lengths at two additional error rates with two seeds each. It compares all 8,192 decisions per build against a separate, equally seeded random stream. It also checks aggregate counts and the identity and length of each delivered frame. Reversing probabilities within a band of 256 lengths preserves the distribution of totals. The new comparison rejects that change at 1,401 bytes on seed 101. This check depends on the simulator's draw order.

The CAN tests also count every arbitration sample, pair sample times with receiver ports, check confirmations and acknowledgment suppression, and isolate all 16 masked acceptance bits. A separate CAN FD calculation checks stuffing and duration for both identifier formats, every length code and two payload patterns.

**FlexRay, SOME/IP and wireless.** The [static-slot checks](../../tests/protocol/flexray/static-communication.md) count host deliveries and inspect null-frame payload and preamble. [Directed discovery](../../tests/protocol/someip/discovery.md) now checks the next request after expiry, the offer, destination, timeout and absence of redundant Finds. The [OCB retry check](../../tests/protocol/wifi/itsg5/ocb-edca.md) binds both final notifications to the original packet at the ninth acknowledgment timeout.

**Cooperative Awareness Messages (CAMs).** Vehicles can opt into periodic position fixes with `positionUpdateInterval`. Zero keeps sampling on demand. The largest permitted interval is 32,766 ms to allow for truncation to milliseconds. Roadside units require zero. Detailed logs now include provider coordinates and received CAM bytes. The [trace check](../../python/rodas/automotive/cam_trace.py) joins the sampled fix, transmission and received payload by packet tree.

With a 37 ms update interval, the first relevant CAM carries the 1.073 s fix even though generation happens later. The [connected vehicle](../../examples/automotive/connected/README.md) withdraws advice at 1.153 s and the [merge vehicle](../../examples/automotive/merge/README.md) at 1.253 s. The merge trace also crosses the 16-bit timestamp wrap. These times measure age since the provider read. The mobility state itself may be older.

**SUMO.** The [intersection fixture](../../tests/misc/sumo/SumoItsG5Intersection.test) now crosses the one-hour boundary, requires usable state before an older message arrives and checks that advice is active before the 600 ms release. Release builds also check vehicle speed, mobility rollback, synchronous callbacks, advisory delivery, invalid requests and the exact sequence of overlapping speed limits.

## Review and execution

Fresh reviewers examined test sources, helpers and reference material without production implementation sources, prior verdicts or execution results. They started with 927 earlier claims and six new ones, then added ten. Follow-up reviews revisited changed CAN and SUMO fixtures. The [input hashes](inputs.sha256) cover 577 files, including test support from extended INET. The final tested RODAS source is `cdd9f86`. The extended INET tree is `a89dc9f21ee31a6dc6c08a23764506a74545fb8c`.

| Area | Files | Claims | Supported | Regression | Weak | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| CAN | 45 | 227 | 86 | 136 | 5 | 0 |
| FlexRay | 82 | 197 | 84 | 113 | 0 | 0 |
| LIN, ISO-TP, SOME/IP and other fixtures | 14 | 81 | 34 | 45 | 0 | 2 |
| Wireless and ITS | 28 | 152 | 78 | 69 | 0 | 5 |
| SUMO | 27 | 95 | 9 | 86 | 0 | 0 |
| Python | 33 | 191 | 13 | 178 | 0 | 0 |
| **Total** | **229** | **943** | **304** | **627** | **5** | **7** |

Supported means the test directly checks the cited provision for its scenario. Regression covers a model behavior or a narrower expectation. Weak means a counterexample can pass. Unresolved means the available references cannot settle the expectation. A passing release run establishes only the comparisons active in that build.

## Verification

The verification used OMNeT++ 6.5.0 and the [extended framework](../../README.md#extended-framework). Push checks on GitHub use a smaller stock INET selection. The results here refer to local runs.

| Check | Result |
| --- | --- |
| Native fixtures | All 196 passed in debug and release with zero skips, 270 positive protocol verdicts per build and the expected rejection of invalid DENM coordinates. |
| Python | All 80 unit tests across 16 files passed. The 17 scenario scripts passed in 33 invocations. The repetition check runs in release only. |
| CAM | Each build matched seven middle-to-rear packet trees and 72 ramp-to-main trees. Both accepted vehicle intervals of zero and 32,766 ms and rejected negative and 32,767 ms intervals. Roadside units accepted zero and rejected 1 ms. |
| Platform | The 50-run summaries were byte-identical across builds and to review ten. All 1,020 scalar and 787 vector records matched by configuration. Process IDs, timestamps and paths varied. |
| Integration | Both smoke checks and the SUMO follow-up with OSG and QuadTree passed. The 4,000-command replay retained the prior input and output digests. |
| Negative controls | 47 native mutations, 16 CAM trace edits and seven [earlier probes](../automotive-sixth-review/probes.py) all failed for the intended reasons. |

The primary run record uses the last successful verification of each final source. A second pass used the four-worker runner with unused INET example packages excluded. The intersection checks changed during that pass. All four revised SUMO fixtures were repeated together on the final sources in each mode. Concurrent workloads make these timings unsuitable for a performance comparison.

### Reproduce the checks

Build both modes as described in the [test guide](../../tests/README.md). Activate the matching OMNeT++, extended INET and RODAS environments. Run these commands in Bash from the repository root with normal Python assertions enabled.

```bash
set -e
review=audit/automotive-eleventh-review
mapfile -t fixtures < <(git ls-files 'tests/*.test')
make check-python
for mode in debug release; do
    MODE=$mode tests/smoke
    MODE=$mode OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials' \
        tests/run-test --jobs 4 --keep-going "${fixtures[@]}"
    results=$(mktemp -d)
    (cd examples/automotive/connected && RODAS_MODE=$mode python3 check.py --results "$results/connected")
    (cd examples/automotive/merge && RODAS_MODE=$mode python3 check.py "$results/merge")
    python3 "$review/cam_controls.py" "$results/connected" "$results/merge"
done
python3 "$review/native_controls.py" --jobs 2
python3 audit/automotive-sixth-review/probes.py
```

The [native controls](native_controls.py) use disposable fixtures. For example, `--only can-NF02` reverses the probabilities within each length band. The [CAM controls](cam_controls.py) alter a received timestamp or latitude, remove the provider read, or remove the reception. The source traces stay intact. The remaining scenario scripts and the separate feature migration unit tests are listed in the [run record](runs.csv).
