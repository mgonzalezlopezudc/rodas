# Limits of the standards evidence

Six earlier questions remain open. The independent review also flags the bit order of the NGV signaling CRC. The checks below explain what additional evidence would justify a stronger conclusion. The [previous edition comparison](../automotive-ninth-review/standards.md) also covers OFDM timing and NGV padding.

## ISO-TP address position and filler

**mixed-012 and mixed-038.** The [ISO catalogue](https://www.iso.org/standard/84211.html) identifies the 2024 edition. The [third-party preview](https://standards.isodoc.my/iso/ISO%2015765-2-2024%20PDF.pdf#page=43) defines the eight-bit target address in §8.3.2.3. Its last visible page, numbered 37, covers normal addressing. Neither the extended mapping in §10.3.4 nor the complete padding rules in §11.3.2 are present. No licensed copy was available to authenticate or complete the text. Keep the specific byte-zero and 0xCC expectations for the selected vectors. Neither establishes the permitted alternatives.

## GeoNetworking dimensions and media information

**radio-057.** In [ETSI TS 103 836-4-1 V2.2.1](https://www.etsi.org/deliver/etsi_ts/103800_103899/1038360401/02.02.01_60/ts_1038360401v020201p.pdf), Table 36 assigns the first request dimension to both fields. Tables 14 and 38 distinguish the two. The [earlier V2.1.1](https://www.etsi.org/deliver/etsi_ts/103800_103899/1038360401/02.01.01_60/ts_1038360401v020101p.pdf) also repeats the first dimension. The fixture retains the requested 40 m and 20 m axes. Copying 40 m twice would change the region.

**radio-090.** In both base editions, Table 13 puts the single-hop media field in octets 36–39 after 4 + 8 + 24 bytes. Table 15 describes a beacon. [Part 4-2 V2.1.1](https://www.etsi.org/deliver/etsi_ts/103800_103899/1038360402/02.01.01_60/ts_1038360402v020101p.pdf#page=14) §6.3.3 refers to Table 15 and assigns 40–43, which would overlap the payload in the base layout. Changing the base edition does not resolve the discrepancy. The peer vectors support 36–39 for the captured exchanges.

## SPATEM time mark

**radio-084.** The local [DSRC.asn](https://forge.etsi.org/rep/ITS/asn1/is_ts103301/-/tree/release2_v2.3.1) matched the SHA-256 digest in [ETSI TS 103 301 V2.3.1](https://www.etsi.org/deliver/etsi_ts/103300_103399/103301/02.03.01_60/ts_103301v020301p.pdf), Table A.6. The TimeMark definition assigns 36000 to times beyond one hour and 36001 to unknown times. At exactly one hour the tick would repeat the publication tick. The [fixture](../../tests/protocol/itsg5/SpatemDissemination.test) checks 3,599.9 s, 3,600 s and 3,700 s. It uses 36000 at equality as a model convention. The definition does not expressly settle equality.

## NGV ACK header

**radio-112.** The 10 MHz sender timeout is independent of the value an ACK carries in its Duration/ID field. For [profile 2 run 10](../../tests/protocol/wifi/itsg5/ItsG5Profile2Formats.test), IEEE Std 802.11-2024 §9.2.5.6 gives 96 − 32 − 64 = 0 µs. Section 31.2.1 substitutes 2 µs for a zero result but names §9.2.5.7, which excludes frames already covered by §9.2.5.6. The modeled 2 µs remains a regression expectation pending clarification.

## Evidence needed to change these verdicts

For ISO-TP, check the two missing clauses in an authenticated copy of ISO 15765-2:2024. For GeoNetworking, look for a correction or interpretation reconciling the two parts and the GBC request mapping. For SPATEM, seek a rule for the equality case. For NGV, seek clarification of which response rule the substitution applies to. Repeating a passing simulation cannot answer these questions.

## New receiver checks

The [DENM test](../../tests/protocol/itsg5/denm-dissemination.md) chooses deletion at expiry, an option under ETSI TS 103 831 V2.3.1 §8.4.1.6. Figure 14 shows deletion before notification. A conforming implementation could choose another permitted behavior.

The [NGV test](../../tests/protocol/wifi/itsg5/ngv-ppdu.md) checks the occupied interval from L-SIG and the FormatViolation reason under IEEE Std 802.11-2024 §32.3.14. The extended radio reports the reason at packet reception end. The observation cannot determine when a physical decoder first recognized the bad CRC.

## NGV signaling CRC bit order

**radio-121.** Distinguish the reaction to a corrupted CRC from generation of the CRC itself. IEEE Std 802.11-2024 Table 32-10 points to §27.3.11.7.3. The [worked comparison](../automotive-seventh-review/standards.md#wi-fi-ack-duration-and-ngv-signaling) gives 0100 under the fixture's coefficient convention for the example following Figure 27-24. The published example gives 0111. The fixture fixes one packing convention. A separate NGV vector with explicit input, bit order and transmitted CRC would help settle the interpretation. The new receive test can distinguish an altered bit from a valid-CRC mode mismatch while this question remains open.
