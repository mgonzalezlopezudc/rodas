# ITS-G5 interoperability and PC5 reference comparison

## ITS-G5 serialized exchange with Vanetza

The live exchange passed one release-mode RODAS run against stock INET 4.8.0, followed by successful Vanetza delivery and decoding of all three return PDUs. The peer harness was compiled against the existing static libraries for Vanetza at `12eb84d6fac022d1b5d942bad08707a0c9a1291a`. Its three generated GeoNetworking PDUs and a vehicle CAM extension vector matched all four stored fixtures byte for byte. The RODAS probe adjusts the incoming BTP-A packet's position timestamp and congestion byte before injection to test the later CAM refresh. [Fixture and reproduction instructions](../../protocol/itsg5/vanetza-interoperability.md)

| Exchange | Fields checked |
| --- | --- |
| BTP-A single-hop broadcast | Destination port 4001, source port 4321 and payload `01 02 03` |
| CAM single-hop broadcast | BTP-B port 2001, station ID and position |
| DENM geographic broadcast | BTP-B port 2002, action ID, event position and 100 m circular area |

The exchange covers unsigned GeoNetworking version 1 at the serialized link-service boundary. It exercises the common packet formats, selected CAM/DENM fields, and SHB congestion-field placement. Its scope excludes radio transmission, secured messages, and the general Release 2 relay and congestion algorithms.

With the stock INET 4.8.0 environment active, repeat the release exchange from the repository root using the pinned checkout and external build and exchange directories.

```sh
MODE=release python3 tests/protocol/itsg5/vanetza/run_interop.py \
    --peer "$peer" --build "$build" --exchange "$exchange" \
    --standards ../rodas-standards/source/etsi --jobs 4
```

| Fixture | SHA-256 of recorded input and fresh peer output |
| --- | --- |
| [peer-btp-a.bin](../../protocol/itsg5/vanetza/fixtures/peer-btp-a.bin) | `ebfdc1e2fbf6145d4c34bd2a966575c1d942b6709a1764c41035f9cc4e0ab84a` |
| [peer-cam.bin](../../protocol/itsg5/vanetza/fixtures/peer-cam.bin) | `29641a43ab014730cb317d156bd12e2258c377665a11c3ead2485ca6d2e55ecb` |
| [peer-denm.bin](../../protocol/itsg5/vanetza/fixtures/peer-denm.bin) | `56ed896623f33ae88330723009ac0fb04356a666b9ab3323110d12588b2b2935` |
| [peer-cam-vlf.uper](../../protocol/itsg5/vanetza/fixtures/peer-cam-vlf.uper) | `027d5710974c64911570b5425c8b2d8dca09c9977c496e94c11af5f171f2f270` |

## PC5 sensing with 5G-LENA

The two fresh RODAS runs completed at their configured limits, 870 ms for `Pc5Collision` and 830 ms for `Pc5`. Both ran in release mode at run 0, repetition 0 and seed set 0. They used OMNeT++ 6.5.0, stock INET 4.8.0 at `d32fbda99f64004f9797f40da6626b1b390cf033`, and Simu5G at `524f22705028bb638ad1d5ccb3069b735354a4a8` with the stock initialization patch. The staged RODAS braking INI and Mode 2 selector source matched the working tree before the optional selection window was added. [Simu5G setup](../../../_scripts/simu5g.md)

At the 810 ms selection, the reference driver injected the received first-stage sidelink control information (SCI) and the transmitting station's unmonitored-slot history into 5G-LENA. The comparison matched the exact retained pairs and reconstructed the initial pairs from the RODAS pool and selection window, checking their count against the trace. The selection and sensing windows, retained history, and zero threshold increase also agreed. [Reference driver, reproduction commands and full candidate lists](../../../integrations/simu5g/sidelink/reference/README.md)

| RODAS configuration | Observation | Candidate result at 810 ms |
| --- | --- | --- |
| `Pc5Collision` | 15 SCI entries on subchannel 0 from slots 712 to 768, at −82.636 dBm | 15 of 30 retained. At each eligible slot from 812 to 868, only subchannel 1 remains. |
| `Pc5` | One unmonitored slot, 712, when the source was transmitting | 20 of 22 retained. Both subchannels are excluded for slot 812. |

The separate RODAS replay matched 16 transmissions and 30 selection passes for `Pc5Collision`, and 6 transmissions and 6 selection passes for `Pc5`.

The freshly compiled candidate driver reproduced the recorded JSON byte for byte. Both files have SHA-256 `221f3182d4aec490c638c6542a257e9444a23f13110e4c8de4bff023cf4cdf5a`. Two controls changed the injected history while retaining the original RODAS candidate decisions. Lowering the SCI power to −130 dBm restored all 30 candidates in 5G-LENA. Removing the source's slot-712 transmission restored all 22 candidates. The comparison rejected both inputs because the selection results differed. [Recorded observations](../../../integrations/simu5g/sidelink/reference/observations.json)

```sh
reference=integrations/simu5g/sidelink/reference
python3 "$reference/compare.py" "$candidate_driver" "$sensing_log" "$history_log" > comparison.json
cmp comparison.json "$reference/observations.json"
```

The upstream `nr-sl-sensing` and `nr-sl-sensing-verification` suites passed 4 of 4 and 14 of 14 checks, respectively, against the complete sidelink-enabled NR library. The reference build used ns-3.49 at `418210e8914e9f6bcb5cddbcc94a2cecb7853b68` and 5G-LENA v5.4 at `d69b728da75e9be36a2f25f9e141106fef78ecf6`. These upstream checks use their own inputs, including two-subchannel allocations, history expiry and threshold relaxation.

The matched profile uses 1 ms slots, single-subchannel allocations and a 100 ms reservation period that preserves the phase of each bitmap. The cross-simulator comparison ends at Mode 2 candidate selection. Evidence for radio or packet-delivery equivalence, arbitrary pool holes, and HARQ would require different scenarios.


## When the two PC5 selectors disagree

**At a 3 ms packet budget, the two selectors retain disjoint sets of the same size.** In six additional comparisons, five final sets matched exactly. The sixth shows why comparing only counts can conceal a scheduling difference. The [paired observations](pc5.csv) list every retained slot and subchannel. These runs used the same pinned release environment as the two comparisons above.

The source is choosing at slot 810 after transmitting in slot 712. Because it could not listen during its own transmission, it treats both subchannels in slot 812 as potentially occupied. If too few candidates survive this exclusion, step 5a of [TS 38.214 V16.11.0 §8.1.4](https://www.etsi.org/deliver/etsi_ts/138200_138299/138214/16.11.00_60/ts_138214v161100p.pdf#page=160) restores the initial set. Both selectors request at least 20% of the original set.

| Pool and budget | RODAS selection | 5G-LENA selection |
| --- | --- | --- |
| All slots, 6 ms | Of eight pairs, six remain in slots 813–815. | Same six pairs |
| One slot in four, 6 ms | Only slot 812 is eligible. Both pairs return after the reset. | Same two pairs and reset |
| All slots, 3 ms | Only slot 812 is eligible. Both pairs return after the reset. | Slots 812 and 813 are eligible. Two pairs survive in 813, so no reset occurs. |

The configured end offset is five slots in all three runs. With a 3 ms budget, the [RODAS selector](../../../integrations/simu5g/src/rodas/cellular/Mode2Pool.cc#L341) ends its window at 812 because that slot ends at time 813 ms. The [upstream selector](https://gitlab.com/cttc-lena/nr/-/blob/d69b728da75e9be36a2f25f9e141106fef78ecf6/model/sidelink/nr-sl-ue-mac.cc#L497) caps the inclusive end offset at the remaining budget of three slots. Its pool minimum is five slots. Under step 1 with that minimum and the same three remaining slots, the specified end offset is three. The original RODAS profile applies the completion deadline during candidate construction. This limits conformance to the reference profile. The default retains that policy for reproducibility.

The [new selection option](../../../integrations/simu5g/sidelink/model.md) separates the two decisions. The [regression fixture](../../misc/cellular/check_window.py) sets the configured end offset to two to exercise the five-slot minimum. With that minimum enabled, the RODAS filter and the reference selector agree on both slot-813 pairs under a 3 ms budget. Since those transmissions would finish at 814 ms, the RODAS sender reports `noCandidate`. With a 6 ms budget both selectors retain the same six pairs in the dense pool and the same two pairs in the sparse pool. The fixture checks the RODAS decision separately. The comparison with 5G-LENA ends at the candidate set.

### Raising a sensing threshold

The other three comparisons narrowed the pool to one subchannel. The same 15 decoded reservations at −82.636 dBm now compete for every candidate. With fewer than three eligible pairs, step 7 raises the threshold in 3 dB increments. Starting at −86 dBm leaves the signal above the threshold even after one increment to −83 dBm. At −80 dBm all 15 pairs return. The two selectors agreed on final increases of 0, 6 and 48 dB for starting thresholds of −82, −86 and −128 dBm respectively. RODAS logged 1, 3 and 17 filter passes. The reference trace establishes the final increase and candidate identities.

### Reproduce the extra comparisons

Use the [full-module procedure](../../../integrations/simu5g/sidelink/reference/README.md) with separate result directories. In the own-transmit command, add `--*.pool.selectionEndSlots=5` and set `packetDelayBudget` and `poolBitmap` to each value in the table. Use the unmodified candidate executable. The two input lines below reproduce the 3 ms case. Change the bitmap and budget in the first line for the other two cases.

```text
1 810 2 5 3 5 -90 3
tx 712
```

For the threshold comparison, use the sensing command with `--*.pool.subchannels=1` and the three values of `rsrpThresholdDbm`. Compile a separate copy of the reference driver with `SUBCHANNELS = 1` and `BANDWIDTH_HZ = 2e6`, keeping the upstream libraries unchanged. For example, the following input recreates the −86 dBm selection from the recorded history.

```bash
{
    echo '1000 810 2 59 70 12 -86 3'
    for slot in $(seq 712 4 768); do
        echo "sci $slot 0 3 -82.636"
    done
} | "$one_channel_driver"
```

Compare the driver's report and candidate pairs with the last source filter line at slot 810. The standard two-case comparison script expects two subchannels and one filter pass. It cannot evaluate these threshold sweeps directly.
