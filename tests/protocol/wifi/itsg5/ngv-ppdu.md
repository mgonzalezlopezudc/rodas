# Single-stream 10 MHz NGV PPDUs

> **Kind:** reference · **Status:** snapshot 2026-12-29 · **Seal:** none · **Owns:** — · **Stands on:** [ITS-G5 C6](../../../../plan/pending/its-g5.md#c6--ieee80211-model-10-mhz-ngv-ppdus)

IEEE Std 802.11-2024 Tables 32-6 and 32-21 define timing and coded bits per symbol. Equation (21-62) gives the initial symbol count, §19.3.11.7.5 determines whether LDPC needs another symbol, and Equation (32-36) inserts a midamble before the next data symbol after each complete interval. Equation (32-8) encodes the resulting duration in L-SIG. ETSI EN 303 797 V2.1.1 §4.3.1 and Table 6 specify the three mandatory 10 MHz modes and the supported periodicities.

| MCS | Midamble period (symbols) | MPDU lengths (B) | Filled PSDU lengths (B) | PHY padding (bits) | Initial data symbols | LDPC extra symbol | PPDU durations (µs) | L-SIG LENGTH |
| --- | ---: | --- | --- | --- | --- | --- | --- | --- |
| 0 | 4 | 466, 467 | 466, 469 | 0, 2 | 144, 145 | No | 1512, 1528 | 549, 555 |
| 1 | 8 | 466, 467 | 466, 472 | 0, 4 | 72, 73 | No | 720, 736 | 252, 258 |
| 3 | 16 | 609, 610 | 609, 622 | 0, 0 | 47, 48 | Yes | 480, 496 | 162, 168 |

For MCS 1 with a 467-byte MAC frame, 73 symbols carry 3,796 bits. Subtract the 16 SERVICE bits and divide by eight. The physical layer service data unit (PSDU) occupies 472 bytes and the PHY adds four bits (§32.3.9.1 and Equations (32-43) and (32-28)). The extended radio models the five extra bytes with zero octets and tracks their count in packet metadata. The receiver can recover the filled length from the SIGNAL fields alone. It uses the metadata to remove the added octets before MAC delivery.

For MCS 3 with 609 bytes, rounding `(8 × 609 + 16) / 104` up gives 47 symbols. The LDPC rate match adds one, and `(48 − 1) / 16` truncated to an integer gives two midambles. The initial fields occupy 80 µs, so this PPDU occupies `80 + 8 × (48 + 2) = 480 µs`. Its L-SIG LENGTH is `3 × ((480 − 40) / 8) − 3 = 162`.

```mermaid
sequenceDiagram
    participant S as NGV sender
    participant R as NGV receiver
    participant L as Legacy peer
    S->>R: L-SIG, RL-SIG, NGV-SIG, RNGV-SIG, training and data
    S-->>L: On-channel energy throughout PPDU
    Note over L: A queued frame defers while the signal is present
    Note over R: First copy at this receiver has a corrupt NGV-SIG CRC
    Note over R: Stay busy through RXTIME and report FormatViolation
    L->>R: Legacy frame after channel access resumes
    S->>R: Second PPDU with valid CRC
    Note over R: Deliver payload 3
```

[NgvPpdu.test](NgvPpdu.test) checks actual on-air width, frequency, duration and typed and serialized SIGNAL fields, along with delivery, legacy deferral and a legacy decode control. The parent lacks the NGV mode set. The model represents the extra symbol and training in airtime and applies packet-level rate-1/2 convolutional error curves as a proxy for LDPC. These checks cover no PHY sensitivity estimates and no channel-estimation gains from midambles.

Run 0 compares the checksum for every 14-bit input with polynomial long division. The two NGV-SIG copies place the first transmitted checksum bit in B14. For example, the high bits of register `0x8C` arrive as `1000` and occupy the packed field as `0x1`. The [standards comparison](../../../reports/conformance/clarifications.md#ngv-sig-crc-order--radio-121) explains the remaining ambiguity.

Runs 0–5 flip one CRC bit in the first PPDU at the NGV receiver only. Both repeated NGV-SIG words use that field. Under §32.3.14 the valid 3 Mb/s legacy SIGNAL words still predict channel occupancy. The test derives RXTIME from the serialized L-SIG LENGTH using Equation (32-41). For example, LENGTH 549 predicts `40 + 8 × ((549 + 3) / 3) = 1512 µs`. From the first reception start, the radio must remain in RECEIVING or BUSY until its first transition to IDLE at that boundary. These states supply physical carrier sense to the MAC. The model exposes no separate PHY-CCA primitive.

The receiver must emit exactly one `ngvSignalCrcFormatViolation` for the corrupted packet tree at reception end. This is a packet-level representation of the PHY-RXEND reason. It does not time the decoding of individual SIGNAL fields. The MAC sees the packet error and only the clean second sender payload reaches the endpoint. Run 6 uses a legacy frame. Run 7 changes the NGV-LTF type from 2x to 1x and recalculates the CRC. This mode mismatch still marks the first packet erroneous, but neither control may report a CRC failure.
