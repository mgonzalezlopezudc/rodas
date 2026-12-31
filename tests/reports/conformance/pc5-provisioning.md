# Release 16 PC5 pool provisioning and coverage transitions

RODAS shares a Mode 2 configuration across three stations. By default the [braking scenario](../../../integrations/simu5g/examples/braking/CellularBraking.ned) selects a preconfigured time bitmap at startup. [Review 88](../black-box/88/README.md) changes the bitmap during a run by supplying acquisition events for common, dedicated and preconfigured resources. Requests made during acquisition continue on the previous map. This exercises the time-resource aspect of [TS 38.331 §5.8.9.1.1][continuity] with scripted inputs. [Review 93](../black-box/93/README.md) instead supplies decoded cell observations and time bitmap fragments. The [network mode](../../../integrations/simu5g/sidelink/model.md#selecting-a-pool-from-decoded-observations) evaluates coverage and chooses a provider. It blocks selection during incomplete acquisition whenever a matching advertisement or target-carrier coverage rules out fallback in this model. This separate policy leaves old-state continuity in network mode open.

[Review 97](../black-box/97/README.md) supplies UPER-encoded SIB12 segments and RRCReconfiguration messages. A complete common map enables slot 414, a dedicated setup selects 516 and release restores the common map at 614. After coverage loss the same network, area and tag restore the stored map in a different cell. The selector checks metadata from a scripted serving-cell report. The transaction begins after radio reception.

[Review 102](../black-box/102/README.md) adds separate receive and transmit time maps, a common exceptional pool and connection events. The destination misses dedicated transmissions outside its receive pool. When sensing becomes unavailable the transmitter draws from the exceptional pool and the destination reports delivery. The [model guide](../../../integrations/simu5g/sidelink/model.md#receive-monitoring-and-exceptional-resources) describes how to supply these inputs.

## What the simulator exercises

TS 38.300 §§5.7.2 and 16.9.3.1 assign Mode 2 resource selection to the transmitting UE and allow operation both inside and outside NG-RAN coverage. Section 16.9.3.3 describes autonomous selection from pools provided by system information or dedicated signalling inside coverage, or by preconfiguration outside coverage. TS 38.331 §9.3 defines the enclosing `SL-PreconfigurationNR` structure. RODAS reads a restricted unaligned Packed Encoding Rules (UPER) value for the inner `SL-ResourcePool-r16` element. It accepts subchannels of ten physical resource blocks (PRBs), one or two subchannels, and an optional starting resource block. Separate parameters set the time bitmap and unavailable slots. The standard's `sl-TimeResource` accepts a 10–160 bit bitmap, while the simulator also accepts shorter scenario patterns. [TS 38.300 V16.21.0, pp. 38 and 135–136][nr-overview] · [TS 38.331 V16.21.0, §§6.3.5 and 9.3][pool-ie] · [Preconfiguration structure][preconfiguration] · [Startup parameters](../../../integrations/simu5g/src/rodas/cellular/Mode2Pool.ned#L18) · [Bitmap processing](../../../integrations/simu5g/src/rodas/cellular/Mode2Pool.cc#L355)

| Stimulus | Observable result and limit |
| --- | --- |
| Supply `0480000000` and `0480000040` with an all-slots bitmap. | The fixture requires one and two decoded subchannels, ten PRBs per subchannel, 11 and 22 candidate pairs, specific SCI bytes and a destination delivery. A valid three-subchannel encoding must exit with the model's profile diagnostic. The candidate-count assertion alone would accept a list of the right size containing the wrong pairs. [Pool fixture](../../misc/cellular/check_pc5_28.py#L9) |
| Add a start RB of 0, 100 or 265 in selected one- and two-subchannel combinations. | The fixture checks the decoded count and start RB, candidate count and SCI information bits, and rejects four controls covering an unsupported count, out-of-range start and nonzero padding. In a separate attempt, a pool starting at RB 100 and subchannel 1 yield a traced start at RB 110. This checks BWP-relative placement at the selector output for one case. A separate delivery count cannot establish which radio frequencies the receiver monitored. [UPER inputs](../../misc/cellular/check_pc5_29.py#L17) · [Rejection controls](../../misc/cellular/check_pc5_29.py#L59) · [Placement assertion](../../misc/cellular/check_pc5_30.py#L42) |
| Change the bitmap and deadline around the request at slot 810. | The fixture compares the exact surviving slot/subchannel pairs and the selected resource or drop. With a 6 ms budget and a five-slot minimum, bitmap `1` selects 813:0 and bitmap `1000` selects 812:0. These are separate initial configurations. [Window assertions](../../misc/cellular/check_window.py#L45) |

These observations support the existing partial assessments for autonomous selection and pool configuration. The three-subchannel rejection is an adapter limit. TS 38.331 allows 1–27 subchannels in the element. The start RB is measured from the first resource block of the sidelink bandwidth part (BWP). The sampled UPER values establish selected field encodings, with no evidence about the completeness of the enclosing configuration, whether the pool fits a configured BWP or interference between different pools. [TS 38.331 §6.3.5, pp. 803–807][pool-ie] · [Independent UPER observations](pc5-29.md#pool-and-service)

## Remaining procedure coverage

Coverage for sidelink is determined per frequency. TS 38.304 §8.1 also permits a cell on another frequency to provide SIB12 configuration for the sidelink carrier. It prohibits using `SL-PreconfigurationNR` when a detected cell provides NR sidelink configuration for the intended carrier, including through inter-carrier configuration. This matters when an otherwise out-of-coverage UE can acquire the pool on a different carrier. [TS 38.304 V16.11.0 §§8.1–8.2, pp. 35–36][cell-selection] · [TS 38.331 §5.8.2, pp. 213–214][nr-via-lte]

| Procedure and trigger | Evidence required for the conditional behavior |
| --- | --- |
| **Common and dedicated provisioning.** On receipt of SIB12, the UE assembles matching segments and applies the configured receive and transmit pools through §§5.8.7–5.8.8. Connected-mode `RRCReconfiguration` can add, modify or release dedicated frequency configurations. Receive monitoring may use target-cell pools supplied with handover, broadcast pools or the preconfigured receive pool under the corresponding conditions. | Supply independently encoded SIB12 segments and a dedicated configuration with distinct transmit and receive pools. Include a value-tag change before assembly. Observe the applied configuration, first transmission and receiver monitoring per frequency. The decoder accepts one common receive pool, and connection events affect the dedicated transmit override. Exercise distinct per-UE resources, handover target monitoring and control channel wrappers. [TS 38.331 §5.2.2.4.13][sib12] · [§5.3.5.14][dedicated] · [§§5.8.7–5.8.8][pool-procedures] |
| **Area validity and coverage transition.** Initial cell selection, reselection and return from coverage loss trigger the system-information acquisition procedure. Eligible, valid stored SIB12 can be reused. For area-scoped SIBs, applicability depends on the network identity, area ID and value tag. Stored SIBs expire three hours after their last successful validity confirmation. Section 5.8.9.1.1 describes continued use of the previous sidelink configuration until the new state's configuration is acquired. | Move a UE across cells with unchanged and changed SIB12 identities or value tags, then remove and restore coverage. Observe which configuration is valid and applied on either side of acquisition. Give the candidate pools disjoint resources so a stale pool is observable. A change to which cell meets the coverage criterion must be represented per sidelink frequency. Serving-cell reports exercise PLMN, area and tag changes. Cell-scoped reuse and expiry still need an end-to-end simulation with a clock that spans three hours. [TS 38.331 §5.2.2.2.1][validity] · [§5.8.9.1.1][continuity] · [TS 38.304 V16.11.0 §8.2, pp. 35–36][cell-selection] |
| **Exceptional Mode 2 selection.** Under the applicable branches of §5.8.8, such as unavailable sensing results for a normal pool with an exceptional pool configured, lower layers use the exceptional pool and random selection. The MAC distinguishes drawing from that pool from drawing from the PHY-reported sensed candidates under TS 38.214 §8.1.4. Scheduled configuration has separate timer and configured-grant branches. | Provide disjoint normal and exceptional pools. Exercise missing and then available normal-pool sensing, tracing the active pool, candidate source and selected opportunity on each side. The model switches on reported availability and draws from the exceptional pool. Derive availability from sensing history and check the scheduled timer branches separately. [TS 38.331 §5.8.8, pp. 223–224][transmit-procedures] · [TS 38.321 V16.13.0 §5.22.1.1, pp. 87–90][mac-selection] · [TS 38.214 V16.11.0 §8.1.4][sensing] |

## LTE and policy boundaries

The Release 16 specifications distinguish the sidelink radio technology from the radio technology that delivers its configuration. An E-UTRA network can carry **NR sidelink** settings in LTE SIB28 or `sl-ConfigDedicatedForNR`. Conversely, NG-RAN can carry **LTE V2X sidelink** settings in NR SIB13 and SIB14, whose handling refers to LTE SIB21 and SIB26. TS 38.300 §16.9.4.1 excludes dynamic LTE V2X sidelink scheduling by SL-V-RNTI in this NG-RAN case. The LTE transmission-pool procedure also has its own coverage, exceptional and geographic pool rules. NR SIB area validity is governed by system-information identifiers. LTE geographic pool selection can instead depend on the UE's coordinates and synchronization reference. [TS 38.331 §§5.2.2.4.14–.15][sib12] · [§5.8.1 Note 1][nr-via-lte] · [TS 36.331 V16.21.0 §§5.2.2.36 and 5.3.5.3][lte-sib28] · [LTE dedicated provisioning][lte-dedicated] · [TS 36.331 §§5.10.13.1–.2][lte-pool] · [TS 38.300 §§16.9.4.1–.3][nr-uu]

LTE PC5, cross-RAT provisioning and operator authorization are outside the assessed NR model. For example, TS 23.287 §5.1.2.2 conditions use of operator-managed resources on cell discovery, network authorization and provisioned radio resources. An authorized UE that finds its serving cell on the intended carrier must use that cell's resource description and must refrain from communication on those resources if the cell supplies none. None of the observed startup scenarios tests that policy decision. [TS 23.287 V16.5.0 §5.1.2.2, pp. 18–19][authorization]

## Reproduction of the startup controls

The release checks used the cellular sources at RODAS revision `fb196ca3`, OMNeT++ 6.5.0, stock INET 4.8.0 (`d32fbda9`) and Simu5G 1.9.0 (`524f2270`) with the [stock compatibility patch](../../../integrations/simu5g/inet-4.8.patch). The core and adapter were rebuilt together. The simulator process mapped both rebuilt libraries, stock INET and the matching Simu5G library. An exploratory run with inconsistent extended INET build paths was excluded from this evidence. [Simu5G preparation](../../../_scripts/simu5g.md)

All four release fixtures below exited with status 0. They confirmed the accepted one- and two-subchannel encodings, the selected start-RB inputs and rejections, and the RB 110 placement described above. At the 3 ms budget, `check_window.py` selected slot 812 with the default window and dropped the packet with a five-slot minimum after both candidates in slot 813 missed the completion deadline. Both 6 ms bitmap cases selected their expected slot.

To run the checks with a configured installation, set `OMNETPP_ROOT`, `INET_ROOT` and `SIMU5G_ROOT` to the corresponding build roots and run from the RODAS repository root.

```bash
mkdir -p out/pc5-scope
export TMPDIR="$PWD/out/pc5-scope"
export PYTHONDONTWRITEBYTECODE=1
export OMNETPP_ROOT INET_ROOT SIMU5G_ROOT
source setenv
make -j4 MODE=release simu5g
for fixture in check_pc5_28 check_pc5_29 check_pc5_30 check_window; do
    python3 "tests/misc/cellular/$fixture.py" --mode release
done
```

The [independent encoder](../../../integrations/simu5g/sidelink/reference/rrc_29.py) ran with Pycrate 0.8.1 and produced the expected accepted field encodings at start RB 0, 100 and 265, including `058000019020` for two subchannels at RB 100.

[nr-overview]: https://www.etsi.org/deliver/etsi_ts/138300_138399/138300/16.21.00_60/ts_138300v162100p.pdf#page=135
[nr-uu]: https://www.etsi.org/deliver/etsi_ts/138300_138399/138300/16.21.00_60/ts_138300v162100p.pdf#page=136
[pool-ie]: https://www.etsi.org/deliver/etsi_ts/138300_138399/138331/16.21.00_60/ts_138331v162100p.pdf#page=803
[preconfiguration]: https://www.etsi.org/deliver/etsi_ts/138300_138399/138331/16.21.00_60/ts_138331v162100p.pdf#page=863
[validity]: https://www.etsi.org/deliver/etsi_ts/138300_138399/138331/16.21.00_60/ts_138331v162100p.pdf#page=34
[sib12]: https://www.etsi.org/deliver/etsi_ts/138300_138399/138331/16.21.00_60/ts_138331v162100p.pdf#page=49
[dedicated]: https://www.etsi.org/deliver/etsi_ts/138300_138399/138331/16.21.00_60/ts_138331v162100p.pdf#page=95
[nr-via-lte]: https://www.etsi.org/deliver/etsi_ts/138300_138399/138331/16.21.00_60/ts_138331v162100p.pdf#page=213
[pool-procedures]: https://www.etsi.org/deliver/etsi_ts/138300_138399/138331/16.21.00_60/ts_138331v162100p.pdf#page=222
[transmit-procedures]: https://www.etsi.org/deliver/etsi_ts/138300_138399/138331/16.21.00_60/ts_138331v162100p.pdf#page=223
[continuity]: https://www.etsi.org/deliver/etsi_ts/138300_138399/138331/16.21.00_60/ts_138331v162100p.pdf#page=225
[cell-selection]: https://www.etsi.org/deliver/etsi_ts/138300_138399/138304/16.11.00_60/ts_138304v161100p.pdf#page=35
[mac-selection]: https://www.etsi.org/deliver/etsi_ts/138300_138399/138321/16.13.00_60/ts_138321v161300p.pdf#page=88
[sensing]: https://www.etsi.org/deliver/etsi_ts/138200_138299/138214/16.11.00_60/ts_138214v161100p.pdf#page=161
[lte-sib28]: https://www.etsi.org/deliver/etsi_ts/136300_136399/136331/16.21.00_60/ts_136331v162100p.pdf#page=71
[lte-dedicated]: https://www.etsi.org/deliver/etsi_ts/136300_136399/136331/16.21.00_60/ts_136331v162100p.pdf#page=130
[lte-pool]: https://www.etsi.org/deliver/etsi_ts/136300_136399/136331/16.21.00_60/ts_136331v162100p.pdf#page=354
[authorization]: https://www.etsi.org/deliver/etsi_ts/123200_123299/123287/16.05.00_60/ts_123287v160500p.pdf#page=18
