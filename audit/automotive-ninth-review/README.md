# Ninth independent review of RODAS tests

**The extended INET build now uses the revised OFDM response deadlines and fills the NGV physical layer service data unit.** Prepare a fresh [extended framework](../../README.md#extended-framework) and rebuild RODAS before using the updated tests. The generated PHY header changed.

The [eighth review](../automotive-eighth-review/README.md) left 47 findings. **34 are resolved**, including the NGV length discrepancy. Seven tests now make stronger observations but still leave part of the original claim unverified. Six standards questions remain unresolved. Reviewers found three additional gaps, leaving **16 open claims in 15 files**.

Use the [finding register](findings.csv) to compare original claims, changes, controls and next checks. The [full assessment](assessments.csv) gives a verdict, line references and reasoning for each claim. The [run record](runs.csv) identifies the final execution logs by SHA-256 digest.

## What changed on the air

* **Retry timing.** When no ACK arrives, the 10 MHz sender now draws its retry backoff 341 µs after DATA starts. The original build used 350 µs. All four access categories accepted the corresponding deadline and rejected the other one.
* **Packet layout.** A 411-byte payload at MCS 1 used to produce 467 bytes followed by 44 PHY padding bits. The same transmission now has 472 bytes and four padding bits. Both layouts occupy the same airtime. The new checks distinguish them and recover the filled length from the serialized headers. All six NGV length vectors passed on the revised tree. Three failed on the original tree.

The [framework comparison and standards notes](standards.md) explain the timing equations, model boundaries and source conflicts. The radio tracks added octets as simulator metadata. These tests establish length and delivery for the selected cases. They do not establish complete MAC aggregation or byte-only recovery of the original payload length.

## What the tests can establish

| Suite | Files | Claims | Supported | Model regression | Weak | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| CAN and diagnostics | 43 | 214 | 81 | 126 | 7 | 0 |
| FlexRay | 82 | 195 | 96 | 99 | 0 | 0 |
| Transport, LIN and other modules | 14 | 76 | 30 | 43 | 1 | 2 |
| Wi-Fi, ITS and GeoNetworking | 28 | 150 | 76 | 68 | 2 | 4 |
| SUMO | 27 | 95 | 9 | 86 | 0 | 0 |
| Python | 28 | 185 | 13 | 172 | 0 | 0 |
| **Total** | **222** | **915** | **305** | **594** | **10** | **6** |

A supported verdict covers a specific provision in the tested case. A model regression protects the behavior described in the row. A weak check can pass even if the stated behavior fails. An unresolved verdict means the available references cannot settle the expectation. A finding can close as a model regression when a test establishes that narrower claim. The register keeps the original wording so readers can see the difference.

### Examples of stronger observations

* **CAN.** Four isolated links each send 160 one-shot CAN XL frames per seed. Two payload lengths (512 and 2,048 bytes) and two data bit error rates (0.00003 and 0.0001) exercise actual transmissions. Each link checks its injection count within four binomial standard deviations, matches received packet trees and requires complementary delivery totals. The range is a fixture tolerance for fixed seeds.
* **FlexRay.** The active star must detect a single wakeup even when another branch sends a complete pattern after forwarding starts. The in-flight test counts host deliveries through 8.999 ms, covering a late duplicate after the expected 8.021 ms delivery.
* **ITS-G5.** The DENM test observes an overlong request through 2.12 seconds, past its requested end at 2.06 seconds. A separate GeoNetworking check ties overflow of the first buffered tree to arrival of the second. The protected Wi-Fi exchange runs with and without ACK loss to distinguish a necessary retry from an unconditional one.
* **SUMO.** Each step completion callback checks the committed snapshot time, notifications and poses. Rejected steps retain the previous poses and dispose of the scripted session. The fake closes on destruction like the two real backends. Its flag cannot prove release of external SUMO resources.
* **Python.** The connected comparison follows the originating DENM through the direct radio signal to rear receipt. It separates the measured transmission start from configured brake engagement. Other checks correlate CAM, MAPEM and SPATEM packet trees with radio events, detect duplicate trips and check missing and repeated replay stages.

## Remaining work

1. **Six CAN claims need local observations.** Arbitration loss, bit errors, fault detection, preface CRC checking, error flag origin and secondary sampling can be inferred from bus decisions or calculated timing. A central decision can produce the same trace without each controller making the claimed comparison. See `can-016`, `can-026`, `can-034`, `can-108`, `can-129` and `can-163`.
2. **SOME/IP discovery remains directed.** The provider monitor counts every non-Offer packet, including errors discarded by the client. A multicast address still triggers a unicast-peer diagnostic. The [discovery fixture](../../tests/protocol/someip/discovery.md) cannot establish multicast Find or repetition-phase behavior (`mixed-N01`).
3. **Three new gaps concern the strength of the claim.** The bounded CAN trials do not establish a general bit error rate law (`can-101`). DENM acceptance after expiry does not prove the table entry was erased (`radio-034`). A bad NGV CRC causes rejection, but the fixture lacks a distinct FormatViolation indication and a busy interval check at the affected receiver (`radio-N01`).
4. **Six reference questions remain qualified.** The available ISO 15765-2:2024 preview lacks the extended address mapping and complete padding provisions. The other questions concern the second broadcast dimension, single-hop media field offsets, a time mark exactly one hour ahead and the NGV ACK Duration/ID cross-reference. See the [source-by-source analysis](standards.md#six-questions-about-the-reference-texts).

## Execution on the corrected build

The runs used OMNeT++ 6.5.0, SUMO 1.25.0 and extended INET base `413f502e0d` with staged tree `a4d46928e6709f4dc2e30bd3272da237d7573dd4`. A separate source preparation reproduced that tree. These local runs do not cover the stock framework.

| Check | Result |
| --- | --- |
| Native fixtures | All 194 passed in each mode with zero skips, 259 positive protocol verdicts and the expected rejection of invalid DENM coordinates. Release covers only checks active in that build. |
| Python | All 66 unit tests in 13 files passed. All 17 scenario scripts passed in 33 invocations. The repetition script uses release. The two runner unit files are execution evidence outside the 222-file claim inventory. |
| Platform | Fifty configurations per mode. Summaries matched byte for byte. All 1,020 scalar and 787 vector records matched by configuration across both builds and both modes. |
| Visualization | Both modes matched 45, 45 and 38 observations for Domain, DomainOutage and DomainCutSingle respectively. |
| Connected vehicles | The direct radio interval was 0.248334 ms in Detailed. Both modes also passed the nine multi-event cases. |
| Smoke checks | Both modes passed. |

The 434 entries in the run record count 388 native invocations, 13 unit files and 33 scenario runs. Each entry uses the final checked source. During test development an initial SUMO expectation omitted the second vehicle's scripted acceleration of 1 m/s². Both modes rejected it. The corrected expectation passed. Smoke checks, negative controls and the paired framework comparison are separate from the 434 entries.

## Review and reproduction

Independent reviewers used frozen test sources, helpers and primary references without implementation source, prior verdicts or simulation results. Implementation tracing and execution were separate. All 913 previous IDs remain. Two additional rows cover live CAN XL trials and a penultimate end-of-frame error. The [input hashes](inputs.sha256) cover 565 files including 30 protocol helpers from extended INET. The final test snapshot is `59bf4f7`.

The initial reviews used `892ba88` for FlexRay and mixed protocols, `92268d4` for CAN, `905f224` for Python and SUMO and `95c689c` for wireless. Independent reviews of the revised discovery and wakeup fixtures at `95c689c`, fault injection and in-flight wakeup at `a5bf1b9`, connected vehicles at `2550319` and SUMO mobility at `59bf4f7` supersede the corresponding earlier rows.

Follow the [test guide](../../tests/README.md) to build the extended framework and protocol libraries. From the repository root with the revised environment active, run the controls below. The Python controls expect the saved release campaign directory. To replay them from the evidence archive, extract `control-inputs.tar.gz` with `tar -xzf control-inputs.tar.gz` and use `--campaign /path/to/control-inputs` in the RODAS checkout. Preserve vector timestamps. A copy with new timestamps caused OMNeT++ to rebuild the index and omit declared empty vectors. All 16 Python controls ran successfully from the extracted archive. The framework comparison takes the original extended checkout as its argument. To reconstruct that checkout, use the preparation script from RODAS commit `654ffdb` and build its release libraries separately.

```sh
review=audit/automotive-ninth-review
python3 "$review/can_controls.py" --jobs 2
python3 "$review/fixture_controls.py"
python3 "$review/radio_controls.py"
RODAS_MODE=release python3 "$review/python_controls.py" --campaign out/nine/campaign-release
python3 "$review/framework_comparison.py" ../inet-rodas-original
python3 audit/automotive-sixth-review/probes.py
```

All 40 earlier weak findings and the incorrect NGV expectation have controls. The 50 controls cover 48 IDs because three former length splits are tested separately. The multicast diagnostic reproduces missing support. Every other control deliberately changes the stimulus, observation or expectation and requires rejection. Seven earlier probes also produced their expected diagnostics.
