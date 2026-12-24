# Timing and conformance decisions

## Use the OFDM timing patch only for the newer editions

The [proposed INET patch](inet-ofdm.patch) changes how long a sender waits for the physical layer to report the start of a response. It is separate from RODAS and was tested with an isolated extended INET build. The main RODAS campaigns still use the original framework. Adopting this patch requires updating the expected timing in [OcbEdca](../../tests/protocol/wifi/itsg5/OcbEdca.test) and checking other users of the same defaults.

| Channel spacing | INET and IEEE 802.11-2012 | IEEE 802.11-2016 onward and proposed patch | Reduction |
| --- | ---: | ---: | ---: |
| 20 MHz | 25 µs | 20 µs | 5 µs |
| 10 MHz | 49 µs | 40 µs | 9 µs |
| 5 MHz | 97 µs | 80 µs | 17 µs |

INET commit `3b5c731eb5a` introduced these three values in February 2015 in `Ieee80211OFDMMode::getPhyRxStartDelay()`. They match IEEE Std 802.11-2012 Table 18-17. The commit does not state its source. IEEE Std 802.11-2016 Table 17-21 is the first base edition examined with the shorter delays. The same row appears in IEEE Std 802.11-2020 Table 17-21 and IEEE Std 802.11-2024 Table 17-24. This comparison does not date the first amendment or draft that changed the values.

### Which exchanges change

In the extended framework, see `src/inet/linklayer/ieee80211/mac/originator/`. The automatic policies add the short interframe space (SIFS), one slot and the predicted response mode's receive-start delay.

| Response | Implementation |
| --- | --- |
| ACK | `OriginatorAckPolicy.cc:41`, `OriginatorQosAckPolicy.cc:139` |
| Block ACK | `OriginatorQosAckPolicy.cc:144` |
| CTS | `RtsPolicy.cc:53`, `QosRtsPolicy.cc:55` |

The patch affects automatic timeouts when the predicted response uses this OFDM implementation, including inherited ERP-OFDM behavior. Explicit timeouts bypass the calculation. The NGV mode has its own delay. A 10 MHz channel alone does not determine the response mode. Changing the deadline can affect retries when the response is absent or starts close to the deadline. It does not shorten DATA airtime.

### Controlled comparison

In the four OCB access categories the first DATA occupies 256 µs. With no ACK reaching the sender, the 10 MHz timeout under IEEE Std 802.11-2020 §10.3.2.11 is 32 + 13 + 40 = 85 µs from DATA end. The next draw should therefore occur 341 µs from DATA start if the sender draws immediately. The original implementation gives 350 µs. The fixture observes draws, subsequent DATA, the retry limit and discard. It does not timestamp the internal expiration callback directly.

| Extended INET release library | Expect 350 µs | Expect 341 µs |
| --- | --- | --- |
| Original | All four passed | All four rejected at first retry draw |
| Patched | All four rejected at first retry draw | All four passed |

The [comparison script](ofdm_comparison.py) also checks the receive-start accessor at 6 Mb/s for all three channel widths. Only 10 MHz was exercised end to end. The full regression campaigns used the original framework, so effects on other scenarios require a separate framework validation.

To reproduce, build the original extended framework and a second copy of the same tree with the patch applied. Use the same OMNeT++ installation and release profile for both. With the original environment active in RODAS, run the following command and supply the patched framework root.

```sh
python3 audit/automotive-eighth-review/ofdm_comparison.py /path/to/patched-inet
```

## NGV signaling and padding

The [NGV test](../../tests/protocol/wifi/itsg5/NgvPpdu.test) changes the CRC field shared by both serialized copies of the first NGV signal. It requires a radio bit error, no delivery of the affected payload and successful delivery of the subsequent valid payload. This proves rejection on the modeled receive path. It cannot establish a separate FormatViolation indication.

**The longer NGV cases expose a second framework discrepancy.** For the 411-byte application payload at MCS 1, the MPDU is 467 bytes. The initial 73 symbols carry 73 × 52 = 3,796 bits. After 16 SERVICE bits, 3,780 bits remain. IEEE Std 802.11-2024 §32.3.9.1 limits PHY padding to seven bits. Equations (32-43) and (32-28) give 472 whole bytes and four remaining bits. The model puts the same number of bits on air using a 467-byte PSDU and 44 PHY padding bits. An airtime test alone would accept both layouts.

| Application bytes and MCS | Extended INET PSDU and PHY pad | Equation (32-43) |
| --- | --- | --- |
| 411, MCS 0 | 467 bytes + 18 bits | 469 bytes + 2 bits |
| 411, MCS 1 | 467 bytes + 44 bits | 472 bytes + 4 bits |
| 554, MCS 3 | 610 bytes + 96 bits | 622 bytes + 0 bits |

To run the standards comparison separately, use `python3 audit/automotive-eighth-review/ngv_padding.py` from the repository root with the extended environment active. It derives the whole-byte length and remaining pad bits from each initial symbol count, runs each case separately and exits nonzero on any deviation. Runs 0, 2 and 4 passed. Runs 1, 3 and 5 failed the padding check.

The fixture pins the observed split as a regression. The proposed timing patch has no effect on padding. The earlier [CRC bit-order qualification](../automotive-seventh-review/standards.md#wi-fi-ack-duration-and-ngv-signaling) still applies.

## Five reference questions carried forward

The [source comparison from review seven](../automotive-seventh-review/standards.md) documents the provisions and examples. The available ISO 15765-2:2024 preview does not settle extended addressing (`mixed-012`) or filler selection (`mixed-038`). The GeoNetworking tables disagree about the second dimension (`radio-057`) and single-hop media field offsets (`radio-090`). The NGV ACK duration cross-reference (`radio-112`) concerns the value in an ACK header. It is independent of the sender's ACK timeout investigated above.
