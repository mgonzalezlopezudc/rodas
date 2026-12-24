# Which wireless expectations changed

The [preparation script](../../_scripts/prepare-inet) applies the [wireless patch](../../_scripts/inet-wireless.patch) after importing the framework files. The staged tree changes from `279218fd8869d80c66b37e5c1d9b6b886dfa0930` to `a4d46928e6709f4dc2e30bd3272da237d7573dd4`. These results apply to the extended framework. Stock INET retains its own behavior.

## Receive-start timing

The [edition comparison](../automotive-eighth-review/standards.md#use-the-ofdm-timing-patch-only-for-the-newer-editions) identifies IEEE Std 802.11-2012 Table 18-17 as the match for the original values. IEEE Std 802.11-2016 and 2020 Table 17-21 and 2024 Table 17-24 use the revised values.

| OFDM channel spacing | Original | Revised |
| --- | ---: | ---: |
| 20 MHz | 25 µs | 20 µs |
| 10 MHz | 49 µs | 40 µs |
| 5 MHz | 97 µs | 80 µs |

A sender waiting for an ACK at 10 MHz allows a 32 µs short interframe space, a 13 µs slot and 40 µs for the PHY to report reception start. In [OcbEdca](../../tests/protocol/wifi/itsg5/OcbEdca.test) the 256 µs DATA transmission therefore puts the retry draw at 341 µs from DATA start. Each framework accepted its own deadline and rejected the other in every access category. The [comparison](framework_comparison.py) also checks the three mode values directly. Other automatic response deadlines using these modes can change, including Block ACK and CTS. This experiment measures the ACK case only.

## NGV padding

The initial data symbols carry a fixed bit budget. IEEE Std 802.11-2024 §32.3.9.1 requires the MAC to fill every available whole byte. Subtract the 16 SERVICE bits and divide the rest by eight. The quotient is the physical layer service data unit (PSDU) length and the remainder is the PHY pad, per Equations (32-43) and (32-28).

| Payload, MCS | Initial symbols × bits | Original bytes + bits | Revised bytes + bits |
| --- | ---: | ---: | ---: |
| 410 B, 0 | 144 × 26 | 466 + 0 | 466 + 0 |
| 411 B, 0 | 145 × 26 | 467 + 18 | 469 + 2 |
| 410 B, 1 | 72 × 52 | 466 + 0 | 466 + 0 |
| 411 B, 1 | 73 × 52 | 467 + 44 | 472 + 4 |
| 553 B, 3 | 47 × 104 | 609 + 0 | 609 + 0 |
| 554 B, 3 | 48 × 104 | 610 + 96 | 622 + 0 |

For example, the 411 B payload at MCS 1 leaves 3,780 bits after SERVICE. Five padding octets extend the 467 B MAC frame to 472 B. Four bits remain. The two representations occupy identical airtime. The [fixture](../../tests/protocol/wifi/itsg5/NgvPpdu.test) checks the split, the length recovered from serialized SIGNAL fields, the modeled padding bytes and delivery.

The extended packet-level radio supplies zero octets during encapsulation and strips them using local metadata. This models the length at the PHY boundary. It does not show that the MAC built a standard aggregate or that a byte-only receiver can identify the original frame length. The earlier [CRC interpretation caveat](../automotive-seventh-review/standards.md#wi-fi-ack-duration-and-ngv-signaling) still applies.

## Six questions about the reference texts

### ISO-TP address position and filler

**mixed-012 and mixed-038.** The [ISO catalogue](https://www.iso.org/standard/84211.html) identifies the 2024 edition. The [third-party preview](https://standards.isodoc.my/iso/ISO%2015765-2-2024%20PDF.pdf#page=43) defines the eight-bit target address in §8.3.2.3. Its last visible page, numbered 37, covers normal addressing. Neither the extended mapping in §10.3.4 nor the complete padding rules in §11.3.2 are present. No licensed copy was available to authenticate or complete the text. Keep the specific byte-zero and 0xCC expectations for the selected vectors. Neither establishes the permitted alternatives.

### GeoNetworking dimensions and media information

**radio-057.** In [ETSI TS 103 836-4-1 V2.2.1](https://www.etsi.org/deliver/etsi_ts/103800_103899/1038360401/02.02.01_60/ts_1038360401v020201p.pdf), Table 36 assigns the first request dimension to both fields. Tables 14 and 38 distinguish the two. The [earlier V2.1.1](https://www.etsi.org/deliver/etsi_ts/103800_103899/1038360401/02.01.01_60/ts_1038360401v020101p.pdf) also repeats the first dimension. The fixture retains the requested 40 m and 20 m axes. Copying 40 m twice would change the region.

**radio-090.** In both base editions, Table 13 puts the single-hop media field in octets 36–39 after 4 + 8 + 24 bytes. Table 15 describes a beacon. [Part 4-2 V2.1.1](https://www.etsi.org/deliver/etsi_ts/103800_103899/1038360402/02.01.01_60/ts_1038360402v020101p.pdf#page=14) §6.3.3 refers to Table 15 and assigns 40–43, which would overlap the payload in the base layout. Changing the base edition does not resolve the discrepancy. The peer vectors support 36–39 for the captured exchanges.

### SPATEM time mark

**radio-084.** The local [DSRC.asn](https://forge.etsi.org/rep/ITS/asn1/is_ts103301/-/tree/release2_v2.3.1) matched the SHA-256 digest in [ETSI TS 103 301 V2.3.1](https://www.etsi.org/deliver/etsi_ts/103300_103399/103301/02.03.01_60/ts_103301v020301p.pdf), Table A.6. The TimeMark definition assigns 36000 to times beyond one hour and 36001 to unknown times. At exactly one hour the tick would repeat the publication tick. The [fixture](../../tests/protocol/itsg5/SpatemDissemination.test) checks 3,599.9 s, 3,600 s and 3,700 s. It uses 36000 at equality as a model convention. The definition does not expressly settle equality.

### NGV ACK header

**radio-112.** The 10 MHz sender timeout above is independent of the value an ACK carries in its Duration/ID field. For [profile 2 run 10](../../tests/protocol/wifi/itsg5/ItsG5Profile2Formats.test), IEEE Std 802.11-2024 §9.2.5.6 gives 96 − 32 − 64 = 0 µs. Section 31.2.1 substitutes 2 µs for a zero result but names §9.2.5.7, which excludes frames already covered by §9.2.5.6. The modeled 2 µs remains a regression expectation pending clarification.
