# What the reference texts establish

The platform optimization question is resolved. The other five questions from review six retain explicit model expectations. The evidence below explains why those checks can detect a regression without settling conformance. The IDs match the [finding register](findings.csv).

## ISO-TP target address and padding

**mixed-012 and mixed-038.** [ISO lists the 2024 fourth edition](https://www.iso.org/standard/84211.html). The [third-party preview](https://standards.isodoc.my/iso/ISO%2015765-2-2024%20PDF.pdf#page=37) stops during 10.3.2 and could not be authenticated against a licensed copy. The available tables support the tested lengths. The preview does not supply the later extended-address mapping in 10.3.4 or all applicable padding provisions.

The [addressing test](../../tests/protocol/isotp/Iso15765CanFdAndAddressing.test) checks the selected target in byte zero and a 24-byte CAN FD frame in each direction. The [segmentation test](../../tests/protocol/isotp/Iso15765SingleAndMultiFrame.test) checks each spare byte against 0xCC. These examples give no verdict on the permissibility of a different filler or layout.

## GeoNetworking

**radio-057.** In [ETSI TS 103 836-4-1 V2.2.1](https://www.etsi.org/deliver/etsi_ts/103800_103899/1038360401/02.02.01_60/ts_1038360401v020201p.pdf), Table 36 assigns the request's first dimension to both geographic broadcast fields. Tables 14 and 38 distinguish the two dimensions. The [oriented broadcast test](../../tests/protocol/itsg5/GeoNetworkingOrientedGbc.test) preserves 40 m and 20 m. A literal application of Table 36 would make both 40 m.

**radio-090.** In the same edition, Table 13 places the single-hop broadcast media-dependent data immediately after a four-byte basic header, an eight-byte common header and a 24-byte source position vector. With zero-based offsets this gives bytes 36–39. [ETSI TS 103 836-4-2 V2.1.1](https://www.etsi.org/deliver/etsi_ts/103800_103899/1038360402/02.01.01_60/ts_1038360402v020101p.pdf#page=14), 6.3.3, describes replacing a reserved field, cites Table 15 and lists bytes 40–43. In the reviewed base edition Table 15 describes a beacon and byte 40 starts the single-hop payload. The [Vanetza vectors](../../tests/protocol/itsg5/VanetzaInteroperability.test) use 36–39. Replaying captured peer bytes establishes compatibility with those vectors only.

The ETSI directories for [part 4-1](https://www.etsi.org/deliver/etsi_ts/103800_103899/1038360401/) and [part 4-2](https://www.etsi.org/deliver/etsi_ts/103800_103899/1038360402/) listed no newer edition when checked.

## Wi-Fi ACK duration and NGV signaling

**radio-112.** For [profile 2 run 10](../../tests/protocol/wifi/itsg5/ItsG5Profile2Formats.test), IEEE Std 802.11-2024, 9.2.5.6 gives 96 − 32 − 64 = 0 µs after subtracting the short interframe space and ACK airtime. The exception in 31.2.1 uses 2 µs for a zero result but cites 9.2.5.7, which excludes the response already covered by 9.2.5.6. Retain the modeled 2 µs pending clarification of the cross-reference.

**radio-121.** The [NGV fixture](../../tests/protocol/wifi/itsg5/NgvPpdu.test) now checks the previously masked four CRC bits and the second copy. Table 32-10 points to 27.3.11.7.3 with L = 13. The test divides the independently packed input polynomial by the generator in 19.3.9.4.4. It takes c7 as the constant coefficient and sends c7 first. The model uses a shift register.

There is a separate bit-order qualification. Applying the same polynomial division to the 42-bit example following Figure 27-24 produces a complemented remainder of 0x72. Reading the constant coefficient first gives 0100 for the four bits, while the example gives 0111, the high nibble read most significant bit first. For NGV input 0x2000 the complemented remainder is 0x8C. The two readings give 0011 and 1000 respectively. The new comparison pins the polynomial interpretation. It cannot settle the disagreement with the worked example.

## Python optimization

**python-065.** The [platform checker](../../examples/automotive/platform/check.py) now rejects optimized Python at its own entry point. The [campaign helper](../../python/rodas/automotive/campaign.py) already rejected it, as confirmed in review six. A [negative control](python_controls.py) starts the checker under `python3 -O` and checks for its diagnostic. All six other affected scenario scripts now guard their own comparisons too.

## Retry timing in OCB mode

**radio-130.** In [the contention test](../../tests/protocol/wifi/itsg5/OcbEdca.test), the next retry draw occurs 350 µs after DATA starts. The frame takes 256 µs, leaving 94 µs. IEEE Std 802.11-2020, 10.3.2.11 and Table 17-21, give 32 µs SIFS + 13 µs slot + 40 µs receive-start delay = 85 µs for this 10 MHz case. The 2024 edition retains the 40 µs value in Table 17-24.

The extended INET tree used for the runs returns 49 µs at 10 MHz in `Ieee80211OfdmMode.cc`, lines 146–151. The default in `OriginatorQosAckPolicy.cc`, line 139, adds that value to SIFS and one slot. This accounts for the observed 9 µs difference. The test checks the draw time relative to DATA start. It does not independently observe timer expiry. Before using it for conformance, reconcile the framework value and observe the interval from transmission end to timeout separately from the draw.
