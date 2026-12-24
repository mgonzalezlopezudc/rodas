# Standards evidence for the nine questions from review five

The numbers below refer to the open rows of the [fifth assessment](../automotive-fifth-review/assessments.csv) in file order. The evidence supports testing the ISO-TP examples below with explicit limits on what is required. Retain the two radio expectations as model behavior pending clarification of the cited texts.

## ISO-TP

[ISO identifies edition 4](https://www.iso.org/standard/84211.html), published in April 2024. The clause checks used a [third-party preview of ISO 15765-2:2024](https://standards.isodoc.my/iso/ISO%2015765-2-2024%20PDF.pdf#page=27). The preview was not authenticated against a licensed copy. It ends during clause 10.3.2. In particular, it does not establish all the address mapping and padding rules of later clauses. No text from this preview is bundled with the fixtures.

| ID | Provision | What the fixture can establish |
| --- | --- | --- |
| 21 | 9.6.2, Tables 12 and 14 | In the [extended addressing case](../../tests/protocol/isotp/Iso15765CanFdAndAddressing.test) an address, two control bytes and 20 data bytes occupy 23 bytes. A 24-byte CAN FD frame permits 18–21 data bytes with extended addressing. The check of the target address and the particular pad byte also records the configured model behavior. |
| 22 | 9.8, sender timing on receipt of WAIT | The [flow control scenario](../../tests/protocol/isotp/Iso15765FlowControlAndTimers.test) uses a 10 ms sender timeout. One grant arrives after the original deadline and before the renewed one. A second scenario observes the timeout at WAIT arrival plus 10 ms and then receives a late grant without sending any consecutive frame. These durations are scenario settings. |
| 23 | 9.6.5.3–4 | Each grant permits two consecutive frames. The 5 ms minimum is measured from completion of one consecutive frame to the request for the next. The check pairs the winning packet's tree ID with the CAN confirmation. The interval includes time spent waiting for a renewed grant. |
| 24 | 9.6.3.2 and 9.6.5, Table 19 | A 30-byte first frame length exceeds 29 bytes of storage. The receiver must indicate overflow. Both ends check the three control bytes and the packet identity. The block size and separation time values in an overflow response are model observations. The error signals alone do not prove an upper-layer service confirmation. |
| 26 | 9.6.2 | The [Classical CAN single frame](../../tests/protocol/isotp/Iso15765SingleAndMultiFrame.test) carries a five-byte payload. The test compares the length, all five bytes and the two configured pad bytes. |
| 27 | 9.6.3.1 and 9.6.5 | Length 112 uses the ordinary first frame encoding. Length 5,000 exceeds 4,095 and uses the escape form with a 32-bit length. The first six or 58 data bytes must match the sender. The first grant is checked for permission to continue, unlimited block size and zero separation. |
| 28 | 9.6.4.1–3 | Numbering starts at one after the first frame and wraps from 15 to zero. At 112 bytes the final segment carries one byte. At 5,000 bytes it carries 28 bytes plus one control byte, fitting a 32-byte CAN FD frame. The test distinguishes the payload from the model's 0xCC padding. |

The counter payload repeats after 256 bytes. For these lengths and segment sizes the starts of full consecutive frames are distinct within each transfer. These checks cover the selected payloads and profiles only.

## GeoBroadcast distance b, ID 57

[ETSI TS 103 836-4-1 V2.2.1](https://www.etsi.org/deliver/etsi_TS/103800_103899/1038360401/02.02.01_60/ts_1038360401v020201p.pdf) gives distance b its own field in Table 14. Table 38 retains both dimensions in the indication. Table 36 maps both fields from distance a in the request. The [oriented broadcast fixture](../../tests/protocol/itsg5/GeoNetworkingOrientedGbc.test) uses 40 m and 20 m, so copying the first field into the second would change the geometry and fail. Keeping the two dimensions distinct is the RODAS choice. A normative verdict on the request mapping needs clarification of Table 36.

## NGV ACK duration, ID 60

[Profile 2 run 10](../../tests/protocol/wifi/itsg5/ItsG5Profile2Formats.test) checks an acknowledgement from a next generation vehicular (NGV) station in response to a non-NGV transmission. IEEE Std 802.11-2024, 9.2.5.6 gives 96 − 32 − 64 = 0 µs after subtracting the short interframe space and ACK airtime. Clause 31.2.1 specifies 2 µs for a zero result but refers to 9.2.5.7. That clause excludes responses covered by 9.2.5.6. Both calculations would give zero before applying the exception. The ambiguity concerns whether the exception applies. The test records the 2 µs behavior without treating it as the only compliant outcome.
