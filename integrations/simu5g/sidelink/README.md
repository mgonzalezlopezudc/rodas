# NR-V2X PC5 feasibility

The [experimental Mode 2 braking bearer](model.md) now implements a bounded
slot-level profile in RODAS. The original source audit below explains how its
resource allocation differs from Simu5G’s D2D path and gives a standalone
candidate-filter example.

Simu5G v1.9.0 provides a direct UE-to-UE data path whose resources are assigned
by the serving gNB. In the proposed out-of-coverage NR-V2X experiment, each
vehicle's radio, or user equipment (UE), must select resources autonomously
from a preconfigured pool. That is **Mode 2** of the NR sidelink on PC5, the
direct interface between UEs. Building that path in OMNeT++ requires a new
resource-selection and control-channel model. The existing RODAS
[warning experiment](../../../examples/automotive/sidelink/README.md) already
provides a way to exercise application delivery and vehicle response while
those radio mechanisms are developed. [TS 38.300 V16.21.0 §§5.7 and 16.9.3][38.300]

## What Simu5G can supply

The audit used the Simu5G v1.9.0 release at
`524f22705028bb638ad1d5ccb3069b735354a4a8`. Its NR example places two UEs
under one gNB and compares two-hop infrastructure with a one-hop direct
link. When the example switches modes, the gNB changes which path carries
the traffic. In NR PC5, Mode 1 and Mode 2 instead describe who allocates
resources for the **same direct link**. The project identifies its own
D2D model as a research prototype. [Simu5G NR D2D example][sim-example]
[TS 38.300 V16.21.0 §§5.7.2 and 16.9.3][38.300]

| Mechanism | Evidence from Simu5G | Work for the proposed profile |
| --- | --- | --- |
| Resource ownership | The NR D2D UE inherits the grant-driven `NrMacUe` transmission loop. Its D2D mixin requests resources and stores received `LteSchedulingGrant` objects. The gNB schedules and sends the grants. [NR UE MAC][sim-ue] [UE D2D mixin][sim-ue-d2d] [gNB grant path][sim-grant] | Preconfigure a sidelink pool and implement UE-owned candidate selection, periodic reservations, re-evaluation and reselection without a serving cell. [TS 38.214 §§8.1.4–8.1.7][38.214] [TS 38.321 §§5.22.1.1–5.22.1.2][38.321] [TS 38.331 `SL-ResourcePool`][38.331] |
| Control and sensing | The D2D PHY sends the simulator's ordinary tagged airframes to peer UEs. CQI is a link-quality input used in the example's rate and path choices. [D2D UE PHY][sim-phy] [Simu5G NR D2D example][sim-example] | Model first-stage sidelink control information (SCI) on the Physical Sidelink Control Channel (PSCCH), followed by second-stage SCI and payload on the Physical Sidelink Shared Channel (PSSCH). Record decoded reservations, received power and slots skipped while transmitting. Power measurements for sensing use the reference signals configured by the pool. [TS 38.211 §8][38.211] [TS 38.212 §§8.3–8.4][38.212] [TS 38.214 §§8.1.4 and 8.4.2.1][38.214] |
| Broadcast and feedback | The one-to-many branch classifies IPv4 multicast and the PHY forwards to registered group members. The D2D unicast retransmission scheduler uses feedback mirrored to the gNB. [IP classifier][sim-ip] [D2D UE PHY][sim-phy] [D2D HARQ receive buffer][sim-harq] [NR D2D retransmission scheduler][sim-scheduler] | Use broadcast with feedback disabled in the initial profile. Add no feedback-driven retransmission assumptions from the existing scheduler. For a later unicast or groupcast profile, model the Physical Sidelink Feedback Channel (PSFCH) and its timing explicitly. [TS 38.300 §5.7.4.1][38.300] [TS 38.321 §5.22.1.3][38.321] |
| PC5 service | The SDAP module, which maps QoS flows to data radio bearers for the network interface, explicitly bypasses D2D traffic. The implementation documents the absence of sidelink SDAP. [Simu5G NR SDAP][sim-sdap] | Preserve the encoded warning bytes at the application boundary and document the experimental adaptation. Full PC5 service would also require its addressing and applicable QoS and bearer procedures. [TS 23.287 §§5.2.1 and 5.4.1][23.287] [TS 38.331 `SL-SDAP-Config`][38.331] |
| Propagation and decoding | Simu5G's shared radio medium accounts for path loss, shadowing, fading and interference. Its release notes explain the cellular model's provenance and limits. [Simu5G v1.9.0 release notes][sim-whatsnew] | Evaluate that medium as a host for vehicle-to-vehicle propagation, blockage and interference. Validate the PSCCH and PSSCH decoding assumptions separately before using delay or delivery estimates. |

For an in-process RODAS model, retain the existing warning source, acceptance
checks and SUMO controller and add a distinct experimental PHY and MAC. The
new radio would own the slot clock, physical pool and channel outcomes,
while the application supplies warning bytes, a priority and a deadline.
The RODAS grid tracks scripted visibility, one-period predictions and
five-transmission holds. These are useful controls for comparing application
responses, and the same controls can drive the early radio validation.
[RODAS resource pool](../../../src/rodas/applications/automotive/sidelink/SidelinkPool.cc)

For an independent comparison, 5G-LENA NR-v5.4 with ns-3.49 lists
out-of-coverage Mode 2, sensing-based selection, PSCCH and PSSCH, broadcast,
and sensing and grant traces. A matched exchange can replay exported payload
releases and mobility in both simulators. This would test the choice of
radio assumptions before investing in online coupling for a closed-loop
driving experiment. The comparison remains to be run.
[5G-LENA sidelink scope and limitations][5g-lena]

## Initial scenario

Use the Release 16 editions cited here as the procedure baseline. Choose one
preconfigured n47 carrier with 10 MHz bandwidth and 15 kHz subcarrier
spacing, giving 1 ms slots with normal cyclic prefix. Start with one pool of
two 10-PRB subchannels, where a physical resource block (PRB) is a unit of
frequency allocation. A candidate for the first profile occupies one of
these subchannels in one pool slot. Require the selected transport block to
fit the warning with its bearer overhead before using that width in a radio
run. Use periodic 54-byte warning payloads every 100 ms as in the RODAS
fixture, and start with broadcast, synchronized clocks and one transmission
per warning. The pool size, traffic and fixed synchronization are scenario
choices. [TS 38.101-1 V16.17.0 §5.3E.1][38.101]
[TS 38.211 V16.9.0 §§4.2–4.3 and 8.2][38.211]
[TS 38.331 V16.21.0 `SL-ResourcePool`][38.331]

## Work through a candidate set

The selecting UE learns what its neighbours have reserved by listening
for their SCI before it transmits. For a decoded SCI reservation, an overlap with
a candidate causes exclusion only if the reference signal received power
(RSRP) is strictly greater than the threshold for the received and outgoing
priority pair. A candidate left in the set can still overlap another
transmission, for example when the other transmitter could be heard by the
destination but its SCI could not be decoded by the selecting UE. The filter
therefore supplies eligible choices to the MAC. Packet reception is a
subsequent decision made at a different radio. [TS 38.214 V16.11.0
§8.1.4, steps 3–7][38.214]

Run the standalone calculation from the repository root with Python 3.9
or newer. It supplies the eight candidates in slots 101–104 directly and
takes synthetic reservations already projected into those slots. The
initial threshold is −90 dBm for received priority 2 and −88 dBm for
received priority 5, for one fixed outgoing priority. The retention target
is 50%, or four of the original eight candidates.

```sh
python3 integrations/simu5g/sidelink/candidate_filter.py
```

| Threshold increase | Priority 2 | Priority 5 | Surviving slot:subchannel pairs |
| --- | ---: | ---: | --- |
| 0 dB | −90 dBm | −88 dBm | `104:1` |
| 3 dB | −87 dBm | −85 dBm | `101:1`, `102:0`, `104:1` |
| 6 dB | −84 dBm | −82 dBm | `101:1`, `102:0`, `103:1`, `104:1` |

Initially `104:1` is the only resource without a reservation above threshold.
At +3 dB the −87 dBm reservation at `102:0` equals its threshold, so the
strict comparison admits that candidate. There are still only three
candidates. At +6 dB the −82 dBm reservation at `103:1` also equals its
threshold, bringing the set up to four. The filter then stops and reports
the set to MAC. With `--retained-percent 35` the minimum is three of eight,
so the calculation stops after one increase. [TS 38.214 V16.11.0
§8.1.4, steps 4–7][38.214] [TS 38.331 V16.21.0 `SL-TxPercentageList`][38.331]

The calculation also accepts candidates excluded by projecting hypothetical
reservations from past unmonitored slots. Step 5a reinstates the original grid if
that exclusion alone leaves fewer than the required number, before the
RSRP filter runs. The caller must compute pool membership, sensing
windows, SCI decoding, periodic reservation projection, and any overlaps
of a proposed transmission's own repetitions. The example uses finite
thresholds and a single-slot transmission candidate and ends before the
MAC chooses a resource. [Runnable reference](candidate_filter.py)

## Evidence needed for a radio comparison

1. **Validate the time and frequency grid.** Reconstruct pool slots from the
   configured bitmap and excluded slots. Check both ends of the selection
   and sensing windows and conversion of a 100 ms reservation into logical
   pool slots. Include a pool with holes so physical slot numbers cannot
   silently stand in for logical slot numbers. [TS 38.214 §§8, 8.1.4 and 8.1.7][38.214]
2. **Trace each UE's decisions.** In a clear, visible-competitor and
   hidden-competitor case, record monitored slots, decoded SCI, measured
   RSRP, excluded candidates, threshold passes and the chosen resource.
   Include a slot missed while the selecting UE transmits. Check frequency
   overlap and exact threshold equality against independently enumerated
   grids. Then exercise reservation counters, the keep probability and
   reselection triggers. Compare random selections against the full allowed
   set and use a fixed draw for exact event traces. [TS 38.214 §8.1.4][38.214]
   [TS 38.321 §§5.22.1.1–5.22.1.3][38.321]
3. **Validate decode independently of selection.** Use a clear packet, a
   same-slot transmission on another subchannel, a co-channel reservation collision
   and a transmitting receiver. Record overlap separately from PSCCH and
   PSSCH success. Sweep received power and interference against a stated
   link error model and show how blockage moves the decode outcomes.
4. **Compare the same warnings.** Match payload bytes, generation times,
   geometry, mobility and background demand with the ITS-G5 case. Report
   delivery by distance, consecutive losses, age of the latest accepted
   message and deadline misses before comparing braking under identical
   initial conditions. Repeat across seeds and channel assumptions.

The evidence in this feasibility study is a source audit and a deterministic
candidate calculation. See the [executable profile and replay](model.md) for
the integrated braking experiment and the scope of its radio evidence.

[23.287]: https://www.etsi.org/deliver/etsi_ts/123200_123299/123287/16.05.00_60/ts_123287v160500p.pdf
[38.101]: https://www.etsi.org/deliver/etsi_ts/138100_138199/13810101/16.17.00_60/ts_13810101v161700p.pdf#page=43
[38.211]: https://www.etsi.org/deliver/etsi_ts/138200_138299/138211/16.09.00_60/ts_138211v160900p.pdf
[38.212]: https://www.etsi.org/deliver/etsi_ts/138200_138299/138212/16.14.00_60/ts_138212v161400p.pdf#page=148
[38.214]: https://www.etsi.org/deliver/etsi_ts/138200_138299/138214/16.11.00_60/ts_138214v161100p.pdf#page=160
[38.300]: https://www.etsi.org/deliver/etsi_ts/138300_138399/138300/16.21.00_60/ts_138300v162100p.pdf
[38.321]: https://www.etsi.org/deliver/etsi_ts/138300_138399/138321/16.13.00_60/ts_138321v161300p.pdf#page=88
[38.331]: https://www.etsi.org/deliver/etsi_ts/138300_138399/138331/16.21.00_60/ts_138331v162100p.pdf
[sim-example]: https://github.com/Unipisa/Simu5G/blob/v1.9.0/simulations/nr/d2d/README.txt
[sim-ue]: https://github.com/Unipisa/Simu5G/blob/v1.9.0/src/simu5g/stack/mac/NrMacUe.cc
[sim-ue-d2d]: https://github.com/Unipisa/Simu5G/blob/v1.9.0/src/simu5g/stack/d2d/mac/D2dUeMacBase.h
[sim-grant]: https://github.com/Unipisa/Simu5G/blob/v1.9.0/src/simu5g/stack/mac/LteMacEnb.cc#L316
[sim-phy]: https://github.com/Unipisa/Simu5G/blob/v1.9.0/src/simu5g/stack/d2d/phy/D2dUePhy.h
[sim-ip]: https://github.com/Unipisa/Simu5G/blob/v1.9.0/src/simu5g/stack/d2d/ip2nic/Ip2NicD2D.cc
[sim-harq]: https://github.com/Unipisa/Simu5G/blob/v1.9.0/src/simu5g/stack/d2d/mac/harq/LteHarqBufferRxD2D.cc
[sim-scheduler]: https://github.com/Unipisa/Simu5G/blob/v1.9.0/src/simu5g/stack/d2d/mac/scheduler/NrSchedulerGnbUlD2D.cc
[sim-sdap]: https://github.com/Unipisa/Simu5G/blob/v1.9.0/src/simu5g/stack/sdap/NrSdap.cc#L139
[sim-whatsnew]: https://github.com/Unipisa/Simu5G/blob/v1.9.0/WHATSNEW.md
[5g-lena]: https://5g-lena.cttc.es/features/#sidelink
