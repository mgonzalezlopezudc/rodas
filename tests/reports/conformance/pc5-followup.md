# Mode 2 selection and feedback timing

**The selectors agreed on every retained resource in four additional comparisons. Feedback timing agreed on two of eight occasions.** The [paired records](pc5-paired.csv) give physical slot and subchannel identities for selection and the actual data slot used for each feedback query. Each pair starts from the same RODAS observations. A different first feedback slot could change the retry in a closed simulation, so the second query also starts from the recorded RODAS data slot.

## A reservation in an uneven pool

The bitmap `11001` admits three slots out of five. At 810 ms the source selects a single subchannel from a window that opens two slots later and ends 12 ms after release. For a priority 3 transmission, the RSRP threshold is −90 dBm when the received priority is 1 and −80 dBm otherwise. The received power of −82.636 dBm falls between the two thresholds, so changing only the competitor’s priority changes whether the reservation excludes a resource.

| Slot duration | Received priority | Minimum retained | Initial pairs | Remaining in both | Excluded pair |
| --- | ---: | ---: | ---: | ---: | --- |
| 1 ms | 1 | 20% | 12 | 11 | 814:0 |
| 1 ms | 2 | 20% | 12 | 12 | None |
| 0.5 ms | 1 | 35% | 26 | 25 | 1624:0 |
| 0.25 ms | 1 | 50% | 54 | 53 | 3244:0 |

Each case exceeded the minimum without raising the threshold. These runs exercise different configured fractions, leaving the [earlier threshold-relaxation comparisons](interop.md#when-the-two-pc5-selectors-disagree) as the evidence for repeated passes. The bitmap repeats an integer number of times in 100 ms. As a result, projecting by the logical pool interval gives the same slot as advancing by 100 ms.

A separate RODAS run with bitmap `1101001` shows where that equivalence ends. After removing six reserved positions, the cycle contains 5,848 pool slots. The 100 ms interval converts to 57 logical slots. The competitor transmits at physical slot 714, logical slot 407. The reservation at logical slot 464 maps to physical slot **813**, so the source excludes 813:0 and keeps 814:0. The independent [replay](../../../integrations/simu5g/sidelink/replay.py) agreed on both filter passes. The [5G-LENA pool](https://gitlab.com/cttc-lena/nr/-/blob/d69b728da75e9be36a2f25f9e141106fef78ecf6/model/sidelink/nr-sl-comm-resource-pool.cc#L513) requires an integral number of physical pool periods per reservation, ruling out this seven-slot pattern at 100 ms and μ = 0.

## When a reservation becomes visible after selection

In the [RODAS bearer](../../../integrations/simu5g/sidelink/model.md), the source requests a resource in slot 810. A two-slot processing delay puts the competitor’s slot 808 just outside the available history. At slot 906 the source can use that observation to check its pending transmission in slot 908. With no prior advertisement the source moves from subchannel 0 to 1. Disabling the check leaves the original selection intact.

To exercise pre-emption, the source first advertises a 200 ms reservation in slot 708. The competitor uses a 100 ms interval and chooses 808:0. Both reservations now point at 908:0. When the source has priority 3, a priority 1 competitor makes it move to 908:1, while a priority 4 competitor leaves it on 908:0. Both runs retained the grant at submission. The replay matched three transmissions, five filter passes and six receiver outcomes per run. These are RODAS observations of the enabled pre-emption rule in [TS 38.214 §8.1.4](https://www.etsi.org/deliver/etsi_ts/138200_138299/138214/16.11.00_60/ts_138214v161100p.pdf#page=161) and the distinction between advertised and new resources in [TS 38.321 §5.22.1.2a](https://www.etsi.org/deliver/etsi_ts/138300_138399/138321/16.13.00_60/ts_138321v161300p.pdf#page=93). The reference driver observes the selector only and makes no grant retention or pre-emption decision.

## Why feedback slots differ

[TS 38.213 §16.3](https://www.etsi.org/deliver/etsi_ts/138200_138299/138213/16.11.00_60/ts_138213v161100p.pdf#page=173) numbers pool slots from zero, places an occasion at indices divisible by the period and counts the minimum gap in pool slots. The RODAS runs use a two-pool-slot gap. The reference probe starts at the physical offset used by [the 5G-LENA MAC](https://gitlab.com/cttc-lena/nr/-/blob/d69b728da75e9be36a2f25f9e141106fef78ecf6/model/sidelink/nr-sl-ue-mac.cc#L344) and calls the live [pool predicate](https://gitlab.com/cttc-lena/nr/-/blob/d69b728da75e9be36a2f25f9e141106fef78ecf6/model/sidelink/nr-sl-comm-resource-pool.cc#L220), which counts through the current slot.

For data in slot 812 of an all-slots pool, period 1 gives slot 814 in both models. Period 2 isolates the indexing difference, giving 814 in RODAS and 815 in the reference. Keeping period 1 and using `1000` isolates the gap difference. The next two pool slots are 816 and 820, so RODAS uses 820. The reference starts searching at physical slot 814 and accepts 816. These observations support retaining the current RODAS timing. They leave frequency-domain assignment, feedback decoding and the complete two-radio HARQ exchange open.

## Reproduction and limits

Use the [native build instructions](../../../integrations/simu5g/sidelink/reference/README.md) with ns-3.49 at `418210e8914e9f6bcb5cddbcc94a2cecb7853b68` and 5G-LENA at `d69b728da75e9be36a2f25f9e141106fef78ecf6`. Recompile the candidate driver from this tree. The paired run used OMNeT++ 6.5.0, the release adapter, Simu5G `524f22705028bb638ad1d5ccb3069b735354a4a8` relinked against extended INET tree `39544ff9c850f9cfde76c44488a152466a370540`. The two original observation files also reproduced the original comparison JSON byte for byte with this driver.

```sh
python3 integrations/simu5g/sidelink/reference/paired.py out/lena/native/candidates out/pc5-paired > out/pc5-paired.csv
cmp tests/reports/conformance/pc5-paired.csv out/pc5-paired.csv
```

For the separate seven-slot case run `Pc5Collision` with run number 0, no Uu UEs, the middle brake at 710 ms, the specified bitmap and a simulation limit of 850 ms. For the late check use the same configuration, the default all-slots bitmap of that configuration, middle brake at 806 ms, limit 916 ms, sensing processing 2, selection end 98, budget 99 ms, source preference 192, competitor priority 1 and `lateCheckSlots` 2 or 0. For the advertised case use 2, enable pre-emption, set the two reservation periods as above and release the front brake at 610 ms with 200 ms repetition for 300 ms. Set all 64 thresholds to −90 dBm except those for received priority 3, which use −80 dBm so the competitor can select 808:0. Compare competitor priorities 1 and 4.

The upstream error-model suite passed 23 checks, the transport-block-size suite passed two and the HARQ suite passed 53, including its own PSFCH assignment check. These results establish that the pinned implementation meets its own expectations, including the feedback convention that differs from RODAS. Reproduce the three suites from the repository root with the same debug build and Bash.

```sh
n="$PWD/out/lena/ns-3"
mkdir -p out/pc5-upstream
cd out/pc5-upstream
c++ -std=c++23 -I"$n/build/include" -DNS3_ASSERT_ENABLE -DNS3_LOG_ENABLE \
    "$n/utils/test-runner.cc" \
    "$n"/contrib/nr/test/sidelink/nr-sl-{error-model-test,transport-block-size-test,harq-test,verification-test-utils}.cc \
    "$n"/build/lib/*.so -Wl,-rpath,"$n/build/lib" -o runner
for suite in nr-sl-error-model nr-sl-transport-block-size nr-sl-harq; do
    ./runner --suite="$suite" --verbose
done
```

The upstream runs exercise 5G-LENA’s own link abstraction and slot structure. RODAS still uses a configured block capacity and SINR thresholds. The comparisons do not establish bit-level coding, propagation, packet delivery or end-to-end equivalence.
