# Standards evidence and missing cases

The seven questions below remain open at RODAS `85c6f4a`. In each case a passing test still protects a particular choice. Changing the choice requires more evidence than repeating the simulation.

## Which requirements remain uncertain?

| Claim | What the test establishes | What would settle the question |
| --- | --- | --- |
| mixed-012 | The two extended ISO-TP exchanges carry target 0x55 or 0x33 in the first CAN data byte. | Check the mapping for extended addressing in ISO 15765-2:2024 §10.3.4. The [available preview](https://standards.isodoc.my/iso/ISO%2015765-2-2024%20PDF.pdf#page=43) ends during normal addressing. Payload capacity alone does not establish byte position. |
| mixed-038 | The ISO-TP fixtures check 0xCC filler and changing one sender to 0xA5. | Obtain §11.3.2 of the [2024 edition](https://www.iso.org/standard/84211.html). The preview's examples give padded lengths but do not settle which filler values the profile permits. |
| radio-057 | The oriented GeoBroadcast uses distinct axes of 40 m and 20 m. | [ETSI TS 103 836-4-1 V2.2.1](https://www.etsi.org/deliver/etsi_ts/103800_103899/1038360401/02.02.01_60/ts_1038360401v020201p.pdf) Tables 14 and 38 distinguish the dimensions. Table 36 maps both from the first request dimension. A correction to the request mapping would resolve this. |
| radio-090 | The two outgoing single-hop broadcasts carry the peer's congestion information at offsets 36–39. | Part 4-1 Table 13 places the word after 4 + 8 + 24 bytes. [Part 4-2 V2.1.1](https://www.etsi.org/deliver/etsi_ts/103800_103899/1038360402/02.01.01_60/ts_1038360402v020101p.pdf#page=14) §6.3.3 cites Table 15 and gives 40–43, overlapping the transport header in these packets. An authoritative reconciliation is needed. |
| radio-NV01 | At 3,599.9 s the time is finite. At exactly 3,600 s the model uses 36000. | The [DSRC ASN.1](https://forge.etsi.org/rep/ITS/asn1/is_ts103301/-/tree/release2_v2.3.1) file's SHA-256 matched [TS 103 301 V2.3.1](https://www.etsi.org/deliver/etsi_ts/103300_103399/103301/02.03.01_60/ts_103301v020301p.pdf) Table A.6. Lines 1877–1887 specify 36000 for intervals greater than one hour. Equality needs clarification. |
| radio-112 | [Profile 2 run 10](../../tests/protocol/wifi/itsg5/ItsG5Profile2Formats.test#L115) checks a 2 µs ACK Duration/ID. | IEEE Std 802.11-2024 §9.2.5.6 gives 96 − 32 − 64 = 0 µs. The substitution in §31.2.1 points to §9.2.5.7, which excludes responses covered by §9.2.5.6. Seek a corrected cross-reference or interpretation. |
| radio-121 | [NGV-SIG](../../tests/protocol/wifi/itsg5/NgvPpdu.test#L157) follows the polynomial coefficient order in IEEE Std 802.11-2024 §27.3.11.7.3 via Table 32-10. | Resolve the disagreement with the published example using an authoritative vector that states the serial input and transmitted bit order. |

### Why the CRC example matters

I recalculated the 42-bit example following Figure 27-24 with an eight-bit shift register initialized to all ones. For each input bit, shift left, keeping eight bits. If the previous top bit differs from the input, XOR the result with 0x07. Complement the final byte. The example gives 0x72. The [2016 working group discussion](https://www.ieee802.org/11/email/stds-802-11-tgax/msg00523.html) concerns an earlier draft and does not resolve the example in the 2024 edition.

| Serial input | Complemented result | Constant coefficient first, as tested | High four bits first |
| --- | --- | --- | --- |
| 42-bit worked example | 0x72 | 0100 | 0111, as printed |
| NGV field 0x2000, B0 through B13 | 0x8C | 0011 | 1000 |

The discrepancy affects the bits transmitted. Checking that a flipped bit is rejected remains useful under either convention.

## Which cases should be added?

These are targeted gaps found by comparing individual requirements and roles with neighboring tests. This review did not make a complete clause inventory for every standard.

1. **ISO-TP receiver sequence error.** [ISO 15765-2:2024 §9.6.4.4](https://standards.isodoc.my/iso/ISO%2015765-2-2024%20PDF.pdf#page=33) specifies abort and a wrong-sequence indication. The [segmentation fixture](../../tests/protocol/isotp/Iso15765SingleAndMultiFrame.test#L109) exercises a correct wrap. Inject 2 when 1 is due, then duplicate 15 when 0 is due in a second transfer. Require reception of the offending frame, abort, the specific upper-layer result and no completed message. Follow with a valid transfer. A diagnostic signal alone would cover only the model's error reporting.
2. **SOME/IP discovery and request identity.** I checked the [R24-11 discovery specification](https://www.autosar.org/fileadmin/standards/R24-11/FO/AUTOSAR_FO_PRS_SOMEIPServiceDiscoveryProtocol.pdf) separately because the shared copy is R21-11. Requirements 00351 and 00825 cover Find fields and matching. Requirement 00501 in the basic client profile specifies multicast discovery. Directed delivery in the [fixture](../../tests/protocol/someip/SomeIpDiscovery.test) can support field checks without proving that profile. Exercise a wildcard instance beside an exact mismatch. Under SOME/IP R22-11 00704, use two distinct successful request IDs and check each response against its own request. A constant ID can satisfy the single successful value.
3. **Vulnerable road user messages.** Both checked-in vectors were regenerated byte for byte with the [independent UPER generator](../../tests/protocol/itsg5/vam_vectors.py), the V2.4.1 VAM module and its CDD revision 60799344. The 34-byte cyclist and 118-byte rich examples do not exercise all choices. Add a pedestrian profile and rectangular or polygonal cluster geometry, and assert decoded fields before re-encoding. The CDD definitions of Shape, VruClusterInformation and VruProfileAndSubprofile give the alternatives. Keep codec checks separate from whether a cluster operation is permitted in a traffic scenario.
4. **CAN monitor and retry identity.** For [mixed-generation reception](../../tests/protocol/can/Iso11898MixedGenerationAndAck.test), silence is observed through ACK contributions and MAC submissions. To cover ISO 11898-1:2024 §6.6.20 more fully, challenge the monitor with a corrupted frame and observe its own flag and drive requests alongside an active peer. For [queue reselection](../../tests/protocol/can/Iso11898QueueingAndLoopback.test#L97), bind the losing bid to ID 0x300 and trace that same bid after 0x100. Observing their later order alone cannot identify the original loser.
5. **FlexRay startup and LIN priority.** Keep the mirrored A-first startup and reversed sporadic list as permanent controls if the aim is to distinguish timing and list order from a fixed channel or identifier preference. The [probe record](controls.md) gives the stimulus and observed result for each. The relevant references are FlexRay Protocol 3.0.1 §8.4.2 and LIN 2.2A §§2.3.3.3 and 9.2.4.2.
