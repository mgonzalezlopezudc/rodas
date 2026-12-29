# PC5 feedback, link budget and delivery

RODAS used the Release 16 feedback slot in all eight queries. The pinned 5G-LENA MAC returned a different slot in six. Both models completed unicast delivery on the first attempt and following negative feedback in separate cases. When given the same signal-to-interference-plus-noise ratio (SINR) at the receiver, their payload decoders made different decisions. The two simulators use different link abstractions, and the complete runs deliver different application messages.

## The feedback slot follows the logical pool clock

[TS 38.214 V16.11.0 §8](https://www.etsi.org/deliver/etsi_ts/138200_138299/138214/16.11.00_60/ts_138214v161100p.pdf#page=156) reindexes the slots remaining after pool exclusions and bitmap application from zero. [TS 38.213 V16.11.0 §16.3](https://www.etsi.org/deliver/etsi_ts/138200_138299/138213/16.11.00_60/ts_138213v161100p.pdf#page=173) places PSFCH occasions where that index is a multiple of the period and counts the minimum gap in pool slots. For an all-slots pool with period two, data in slot 812 is followed by eligible feedback in slot 814. With period one and bitmap `1000`, 816 is only the first pool slot after 812, so the first eligible feedback is in 820.

The [native probe](../../../integrations/simu5g/sidelink/reference/candidates.cc) calls `NrSlUeMac::GetPsfchOccasionSlot` on the linked 5G-LENA MAC. That routine begins at the data slot plus a physical offset, and the pool predicate counts the current slot before applying the modulo test. Those two conventions yield 815 in the all-slots case and 816 in the sparse case. An independent enumeration of the TS rule reproduced RODAS's eight occasions, including the case where both effects act together. The eight queries use the exact RODAS data slots in the [earlier paired traces](pc5-paired.csv), so different feedback times in a closed simulation cannot change the probe's input. Retain the RODAS timing. This comparison covers time assignment and leaves the PSFCH frequency and cyclic-shift mapping open. [Reference MAC](https://gitlab.com/cttc-lena/nr/-/blob/d69b728da75e9be36a2f25f9e141106fef78ecf6/model/sidelink/nr-sl-ue-mac.cc#L343) · [Reference pool](https://gitlab.com/cttc-lena/nr/-/blob/d69b728da75e9be36a2f25f9e141106fef78ecf6/model/sidelink/nr-sl-comm-resource-pool.cc#L204)

## Capacity and decoding respond to different inputs

RODAS submitted a 54-byte DENM with eight bytes of modeled bearer overhead. A configured 61-byte block rejected it before any transmission. With 62 bytes the source transmitted in slot 812 and the rear DENM accepted the original bytes. This establishes the admission boundary of the configured block model.

The linked NR pool calculates transport block size from modulation and coding scheme (MCS), allocation width and resource elements consumed by control and feedback. For ten physical resource blocks per subchannel, two PSCCH symbols and two DM-RS symbols, its MCS table 1 returned the following byte capacities. PSFCH reduces the available PSSCH symbols by three in this profile. [TS 38.214 §8.1.3.2](https://www.etsi.org/deliver/etsi_ts/138200_138299/138214/16.11.00_60/ts_138214v161100p.pdf#page=159) · [5G-LENA capacity calculation](https://gitlab.com/cttc-lena/nr/-/blob/d69b728da75e9be36a2f25f9e141106fef78ecf6/model/sidelink/nr-sl-comm-resource-pool.cc#L647)

| MCS | One subchannel, no PSFCH | One subchannel, with PSFCH | Two subchannels, no PSFCH | Two subchannels, with PSFCH |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 23 | 12 | 63 | 40 |
| 5 | 92 | 60 | 217 | 149 |
| 6 | 111 | 72 | 261 | 177 |
| 14 | 277 | 177 | 624 | 437 |

A 62-byte requirement fits in one subchannel at MCS 5 only in a slot without PSFCH under this profile. RODAS has one configured capacity for all slots, so it cannot represent that distinction. Its data decoder also uses a SINR threshold and a sum of linear SINRs after successful second-stage SCI. The native static model uses tabulated error probabilities and redundancy versions. At 6 dB for data MCS 14, the native transport block error probability was approximately 0.99997 after one copy and 0 after two. The RODAS default threshold of 2 dB accepts the first copy at the same SINR when control decodes. These are model outputs. Neither run encodes and decodes the sidelink waveform. The native static curves derive from an AWGN simulation campaign in band n14. In the native example the default PSSCH error decision already accounts for SCI-2 failures through its calibration, while RODAS applies a separate SCI-2 threshold. [5G-LENA static model](https://gitlab.com/cttc-lena/nr/-/blob/d69b728da75e9be36a2f25f9e141106fef78ecf6/model/sidelink/nr-sl-static-error-model.h#L18) · [Reference SCI-2 decision](https://gitlab.com/cttc-lena/nr/-/blob/d69b728da75e9be36a2f25f9e141106fef78ecf6/model/sidelink/nr-sl-spectrum-phy.cc#L1019)

## Matched power and live delivery

At 5.9 GHz and 20 dBm transmit power, the RODAS clear-scenario power inferred from logged SINR and configured noise agreed with the independent ns-3 Friis model at the two observed distances. At 50 m the two values were −61.8442 and −61.844224 dBm. At 100 m they were −67.8648 and −67.864823 dBm. The comparison resolves differences only to the precision of the RODAS log. It exercises free-space attenuation for an interference-free slot. Agreement on that formula leaves vehicle blockage, multipath, shadowing and propagation delay unvalidated.

The live RODAS runs use `Pc5Harq`, run 0, the all-slots pool, no Uu devices and one warning submitted at 810 ms. The clear run gave the rear radio 37.1352 dB SINR at 100 m, so the warning was accepted at 813 ms, the source received the ACK and the brake actuated at 817.146075 ms. Increasing only the data threshold to 39 dB triggered a NACK and a retry. The combined SINR reached 40.1455 dB, the warning was accepted at 818 ms, the source received an ACK and the brake actuated at 822.146075 ms. Setting the feedback threshold to 100 dB caused the sender to miss the ACKs and retry, while the rear accepted and acted on the message once. At a 100 dB **data** threshold, both attempts failed and the receiver produced no acceptance, brake command or actuation.

The stock 5G-LENA HARQ example runs a two-radio UDP exchange at MCS 14 with 200-byte packets in an urban line-of-sight channel, no shadowing and the static link error model. It delivers all three packets on the first attempt at 100 m. Synthetic 10 km and 20 km separations reduce the input to 6.85088 and 1.82368 dB, respectively, and exercise the transitions in the link model. At 6.85088 dB, each RV 0 attempt failed and received a NACK. Each RV 2 retry then delivered the packet and received an ACK. At 1.82368 dB, both attempts failed for all three packets. The long-distance runs are stress inputs and do not estimate operational NR-V2X range. [5G-LENA HARQ example](https://gitlab.com/cttc-lena/nr/-/blob/d69b728da75e9be36a2f25f9e141106fef78ecf6/examples/sidelink/nr-sl-harq-example.cc)

Reducing only RODAS transmit power at a fixed 100 m matched the native per-attempt SINRs. With the default 2 dB threshold RODAS delivered on attempt one at 6.85088 dB and on attempt two at 1.82368 dB. The native example needed a retry at the higher SINR and exhausted its two attempts at the lower SINR. These comparisons match the decoder input and outcome sequence. The traffic, resource allocation, channel and decoding rules still differ. The exact-byte check covers the in-process RODAS DENM path through acceptance, and the brake command and actuation are recorded separately. The native endpoint is its UDP packet sink.

## Reproduce the observations

The [recorded observations](pc5-next-observations.json) include the attempt slots, feedback outcomes, acceptance and brake times, native redundancy versions and decoder probabilities. RODAS ran with OMNeT++ 6.5.0, Simu5G `524f22705028bb638ad1d5ccb3069b735354a4a8` and the extended INET tree `39544ff9c850f9cfde76c44488a152466a370540`. Use the same release adapter and the [pinned ns-3 and 5G-LENA builds](../../../integrations/simu5g/sidelink/reference/README.md#reproduce-the-comparison). With that environment loaded, run this from the RODAS root. If SQLite headers are in a custom prefix, pass its include directory through `CPLUS_INCLUDE_PATH`.

```bash
set -e
n="$PWD/out/lena/ns-3"
driver="$PWD/integrations/simu5g/sidelink/reference"
out="$PWD/out/pc5-next"
mkdir -p "$out"
flags=(-std=c++23 -I"$n/build/include" -DNS3_ASSERT_ENABLE -DNS3_LOG_ENABLE)
libs=(-L"$n/build/lib" -Wl,-rpath,"$n/build/lib" -lns3.49-nr-debug -lns3.49-core-debug)
c++ "${flags[@]}" "$driver/candidates.cc" "${libs[@]}" -o "$out/candidates"
c++ "${flags[@]}" "$driver/link.cc" "${libs[@]}" \
    -lns3.49-mobility-debug -lns3.49-propagation-debug -o "$out/link"
c++ "${flags[@]}" "$n/contrib/nr/examples/sidelink/nr-sl-harq-example.cc" \
    "$n"/build/lib/*.so -Wl,-rpath,"$n/build/lib" -o "$out/lena-harq"
python3 "$driver/next.py" tests/reports/conformance/pc5-paired.csv \
    "$out/candidates" "$out/link" "$out/lena-harq" "$out/runs" > "$out/observations.json"
cmp tests/reports/conformance/pc5-next-observations.json "$out/observations.json"
```

The updated native and isolated selector drivers reproduced the original candidate observations byte for byte and returned the same eight feedback slots. The isolated build also passed both original upstream sensing suites.
