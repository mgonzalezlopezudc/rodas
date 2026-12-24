# Standards follow-up for ISO-TP and ITS-G5

**Three fixtures now check bytes that could change without failing the earlier tests.** The seven standards questions from [review eleven](../automotive-eleventh-review/standards.md) remain open. The new checks establish RODAS behavior and agreement with the pinned peer. They leave the production implementation unchanged.

## What changed

* **mixed-012** — [Extended addressing](../../tests/protocol/isotp/Iso15765CanFdAndAddressing.test) now follows the same packet tree from ISO-TP through both CAN MACs. Both must expose the expected 24 bytes, including target `55` or `33` in the first byte. Each direction must produce one MAC transmission, one reception and one delivery of the twenty application bytes.
* **mixed-038** — The second addressing run changes only ECU A's filler to `A5`. ECU B must retain `CC`. [Segmentation](../../tests/protocol/isotp/Iso15765SingleAndMultiFrame.test) checks the receiver's bytes before removing padding. It requires two filler bytes in the short Classical CAN frame, six in the final Classical consecutive frame and three in the final CAN FD consecutive frame. The [ISO catalogue](https://www.iso.org/standard/84211.html) identifies the edition. The available [preview](https://standards.isodoc.my/iso/ISO%2015765-2-2024%20PDF.pdf) ends before §§10.3.4 and 11.3.2. The permitted address mappings and padding choices need the complete text.
* **radio-090** — The [regular replay](../../tests/protocol/itsg5/VanetzaInteroperability.test) now checks the [pinned peer's](../../tests/protocol/itsg5/vanetza/interop_peer.cpp) congestion word `99 00 08 00` at offsets 36–39 in both outgoing single-hop packets. The transport header begins at offset 40. [ETSI TS 103 836-4-1 V2.2.1](https://www.etsi.org/deliver/etsi_ts/103800_103899/1038360401/02.02.01_60/ts_1038360401v020201p.pdf) Table 13 supports this layout. [Part 4-2 V2.1.1](https://www.etsi.org/deliver/etsi_ts/103800_103899/1038360402/02.01.01_60/ts_1038360402v020101p.pdf) §6.3.3 refers to the beacon table and lists 40–43 for the same word. The regular run replays stored peer inputs. No external Vanetza process was used.

## Why the other four expectations stayed in place

| Finding | Checked behavior | Unresolved interpretation |
| --- | --- | --- |
| [radio-057](../../tests/protocol/itsg5/GeoNetworkingOrientedGbc.test) | The header and indication preserve the requested 40 m and 20 m axes. | Part 4-1 Tables 14 and 38 distinguish the axes. Table 36 maps both from the first request dimension. |
| [radio-NV01](../../tests/protocol/itsg5/SpatemDissemination.test) | A change 3,599.9 s away has a finite time mark. Exactly 3,600 s maps to indefinite to avoid repeating the publication tick. | The [DSRC module](https://forge.etsi.org/rep/ITS/asn1/is_ts103301/-/tree/release2_v2.3.1) describes times beyond an hour. It leaves equality unspecified. |
| [radio-112](../../tests/protocol/wifi/itsg5/ItsG5Profile2Formats.test) | Run 10 checks a 2 µs ACK Duration/ID. | IEEE 802.11-2024 §9.2.5.6 gives 96 − 32 − 64 = 0 µs. The substitution in §31.2.1 cites §9.2.5.7, which excludes these responses. |
| [radio-121](../../tests/protocol/wifi/itsg5/NgvPpdu.test) | Recomputing the 42-bit example following Figure 27-24 gives complemented remainder `72` hex. The fixture's coefficient order gives `0100`. | The example prints `0111`. An authoritative bit-order clarification or independent NGV vector is still needed. See the [worked comparison](../automotive-seventh-review/standards.md#wi-fi-ack-duration-and-ngv-signaling). |

## Reproduce the checks

Starting revision was `e63e559`. The focused checks used OMNeT++ 6.5.0 and extended INET tree `a89dc9f21ee31a6dc6c08a23764506a74545fb8c`. Each mode passed 13 ISO-TP runs and 36 radio runs across ten fixtures. The [negative controls](controls.py) alter a MAC expectation, filler settings, receive expectations or a captured congestion byte. Each must reach a failed assertion. The [control results](controls.csv) identify the failing event for each case.

After sourcing the [extended environment](../../README.md#extended-framework), run from the repository root in Bash

```bash
for mode in debug release; do
    MODE=$mode tests/run-test --jobs 2 --keep-going tests/protocol/isotp/*.test \
        tests/protocol/itsg5/{SpatemDissemination,GeoNetworkingOrientedGbc,VanetzaInteroperability}.test \
        tests/protocol/wifi/itsg5/{ItsG5Profile2Formats,NgvPpdu}.test
done
python3 audit/automotive-standards-followup/controls.py
```
