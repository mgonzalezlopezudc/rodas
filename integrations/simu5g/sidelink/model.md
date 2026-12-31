# The NR PC5 Mode 2 braking bearer

The [braking experiment](../examples/braking/) carries the lead vehicle's encoded warning directly over a shared PC5 pool. Each modeled radio selects a resource from its own sensing history. The pool coordinates slot timing and computes which radios can decode each transmission. The PC5 path operates independently of the Simu5G infrastructure used by the braking network's other configurations. The [Mode 2 feasibility study](README.md) explains how the two paths allocate resources. [TS 38.300 V16.21.0 §§5.7 and 16.9.3][38.300]

After building the [optional Simu5G integration](../README.md#build-the-optional-modules), run the four controls from the braking example directory. Cmdenv detail includes the chosen resource, each control and data reception, and any feedback.

```sh
cd integrations/simu5g/examples/braking
for case in Pc5 Pc5Collision Pc5Orthogonal Pc5Harq; do
    rodas --release --simu5g -u Cmdenv -c "$case" -r 0 \
        --cmdenv-express-mode=false '--*.pool.cmdenv-log-level=info' > "${case}.log" 2>&1
done
```

| Run | Radio behavior to compare |
| --- | --- |
| `Pc5` | One source sends the warning without a competing transmission. The destination's DENM service receives the original bytes after the selected slot. |
| `Pc5Collision` | Source and competitor choose the same slot and subchannel. Both contribute to the interference at the listening destination. |
| `Pc5Orthogonal` | The two senders choose different subchannels in the same slot. A receiver can decode across those subchannels, while either transmitting station misses the slot. |
| `Pc5Harq` | Unicast with feedback. A raised payload threshold induces a NACK and a bounded retry. |

## From a physical slot to a grant

The default clock uses 1 ms slots, corresponding to numerology μ = 0 at 15 kHz. Setting `numerology` to 1 or 2 gives 0.5 or 0.25 ms slots. The 10,240 ms cycle then spans 20,480 or 40,960 slots. Within each cycle, configured synchronization and non-sidelink slots are removed first, as are evenly distributed reserved slots needed to make the remaining count divisible by the bitmap length. The bitmap then decides which physical slots belong to the pool. Number the survivors consecutively to obtain **logical slots**, with the sequence continuing across cycle boundaries. At most two 10-PRB subchannels are modeled, and one transport block occupies one subchannel. [TS 38.211 V16.9.0 §§4.2–4.3][38.211] [TS 38.214 V16.11.0 §8][38.214]

The default bitmap `11101` admits four slots out of every five, so there are 8,192 logical slots per cycle and a 100 ms reservation advances 80 logical slots. The physical selection window after a release in slot 810 starts at 812 and ends at 822. Slot 813 is unavailable under this bitmap, but its absence does not shorten the physical window. The distinction matters at irregular holes because projecting a reservation means counting permitted pool slots, then converting back to a physical slot. The selection window and packet delay budget are experiment settings. [TS 38.214 §§8.1.4 and 8.1.7][38.214]

By default, the radio builds the slot-and-subchannel grid using only slots that can finish by the packet delay budget. The optional `selectionWindowMinSlots` setting separates the inclusive radio window from the application deadline. Set it to 1, 5, 10 or 20 to use the Release 16 minimum at 15 kHz, shared across priorities in this model. The minimum scales by 2<sup>μ</sup>, while the start and end offsets are explicit counts of physical slots. The end offset is the greater of this minimum and `selectionEndSlots`, capped at the remaining budget in whole slots. After the radio reports the surviving resources, the sender removes any whose transmission would finish after the deadline. Zero retains the original behavior. The value comes from configuration, without an RRC exchange. [TS 38.331, SL-SelectionWindowConfig-r16][38.331] [TS 38.214 §8.1.4][38.214]

For example, consider a new request at slot 810 with a 3 ms budget and a five-slot minimum. Slot 813 starts at the deadline, so it participates in sensing but cannot carry a timely transmission. If sensing leaves only that slot, the sender drops the request. Filtering before sensing can instead restore slot 812 when every earlier candidate was excluded. The [paired comparison](../../../tests/reports/conformance/interop.md#when-the-two-pc5-selectors-disagree) explains why both reports can contain two candidates yet lead to different decisions.

To determine which candidates survive, the station consults its sensing history from `n − T0` up to but excluding `n − Tproc,0`. A slot in which the radio was transmitting is unmonitored, so the selector projects a hypothetical reservation across both subchannels. It restores the full grid if this exclusion alone leaves fewer than the configured fraction. It then projects decoded SCI reservations onto the candidate resource and its potential periodic uses. An overlap is excluded only when reference signal received power (RSRP) exceeds the threshold for that pair of priorities. If too few resources remain, the selector raises the thresholds by 3 dB and repeats. By default all stations share one interval. A nonzero `competitorReservationPeriod` assigns the competitor a separate interval. Each interval exceeds the selection window, so the selector projects decoded SCI once using the transmitting station’s interval and checks the selecting station’s potential repetitions at its own interval. An unmonitored slot admits either interval. [TS 38.214 §8.1.4][38.214]

Each initial grant picks a candidate uniformly unless the experiment sets a fixed preference. A 5–15 opportunity counter tracks the grant. After an initial transmission, the next opportunity advances by the logical reservation period. During a later submission, a retained opportunity must still fit within the current window and pass re-evaluation against observed SCI. At counter expiry, the configured keep probability governs whether the station attempts to retain the same resource for another counter interval. A missed window or an excluded opportunity leads to a fresh selection. The default profile reviews retained grants at submission. Setting `lateCheckSlots` to a positive offset within the configured selection window adds one check before the first attempt when the check instant still lies ahead. If new sensing excludes an unadvertised resource, the sender chooses a replacement from the updated report within the original deadline. A replacement keeps the remaining counter and undergoes no further check.

With `preemptionEnabled`, an already advertised opportunity that fits the window is surrendered only if conflicting SCI has strictly higher priority and exceeds the **final** threshold after relaxation. This rule applies both at submission and at the late check. The model implements the enabled setting, without an extra priority cutoff, multi-resource grants, congestion control or a separate check on the retry. See the [paired observations and worked example](../../../tests/reports/conformance/pc5-followup.md). [TS 38.214 §§8.1.4 and 8.1.6][38.214] [TS 38.321 V16.13.0 §5.22.1][38.321]

## Changing the time pool during a run

The default `poolSource` is `preconfigured`, which uses `poolBitmap`. The
`common` and `dedicated` sources use `commonPoolBitmap` and
`dedicatedPoolBitmap`. Supply the corresponding bitmap before selecting
either source. All three share the same frequency, subchannels and
unavailable slots. The optional scenario manager in `CellularBraking`
can change the source between transmissions. For example, these settings
begin acquisition at 360 ms and apply the common map at 460 ms.

```ini
*.hasPoolScenario = true
*.pool.poolBitmap = "0010000000"
*.pool.commonPoolBitmap = "0000100000"
*.poolScenario.script = xml("<script><set-param t='360ms' module='pool' par='poolSource' value='acquiring'/><set-param t='460ms' module='pool' par='poolSource' value='common'/></script>")
```

During acquisition the existing map and grants stay active. A different
bitmap changes the meaning of logical slot indices, so applying it clears
grants, missed slots and sensing observations. Established services remain
in place. A replacement while slot work is scheduled raises an error.
The [transition check](../../../tests/misc/cellular/check_pool_transition.py)
drives all three sources on a single carrier. The script supplies source
events directly.

### Selecting a pool from decoded observations

Set `poolSource = "network"` at startup to let the pool choose between
preconfiguration and a common time map. Use the same scenario manager to
write `networkObservation` between slot transactions. Each update is one
of the following space-separated records.

* `scan` replaces the set of detected cells. Append one group of six
  values per cell in preference order. Each group gives a positive cell
  ID, carrier frequency in Hz, Srxlev and Squal margins in dB, advertised
  sidelink frequency in Hz (zero for none) and value tag from 0 to 31.
  A bare `scan` removes all cells.
* `segment 2 4 1 1 00000` supplies cell 2, tag 4, segment index 1,
  a last-segment flag of one and five bitmap digits. Indices start at zero.
  Matching segments can arrive out of order. A provider or tag change
  discards stored slices. A complete map needs 10 to 160 digits and at
  least one enabled slot. The usable slots must also yield a positive
  logical reservation period for each sender.

For example, `scan 2 3500000000 1 1 5900000000 4` reports a 3.5 GHz cell
providing a map for 5.9 GHz. With the target set to 5.9 GHz, the pool
reports out of coverage because no cell on the target carrier meets
both positive margins. Yet the advertisement prevents fallback to
preconfiguration. After the segment above, `segment 2 4 0 0 00001`
completes the common map `0000100000`.

The model takes the first suitable provider, preferring the target
carrier. When in coverage or when a matching advertisement exists, it
blocks resource selection until a complete common map is available.
Blocking clears grant and sensing history. With neither condition it
uses the preconfigured map. This conservative policy differs from
scripted acquisition, which retains the old map. The
[coverage check](../../../tests/misc/cellular/check_pool_coverage.py)
uses decoded margins and bitmap slices. Radio measurements, cell ranking,
encoded SIB12 messages and per-station receive pools remain outside this
profile.

### Encoded pool configuration

With `poolSource = "network"`, a `serving` observation selects the
[restricted RRC profile](../../../tests/reports/black-box/97/README.md).
The same `networkObservation` input accepts three records for this path.

* `serving 00101 42 1 5900000000 1 1 5900000000 3` supplies the PLMN,
  system information area and one cell observation in the six-field
  format above. Use area −1 for cell-scoped information. This profile
  requires one suitable provider on the target carrier.
* `sib12 1 3 HEX` supplies cell ID, value tag and a hexadecimal
  UPER-encoded SIB12-r16 segment. After all matching segments arrive,
  the selector decodes their concatenated SIB12-IEs value.
* `rrc 1 HEX` supplies a direct UPER RRCReconfiguration from cell 1.
  A dedicated setup takes precedence over the common map. Release
  returns to the available common map. Changing cell or PLMN clears
  the dedicated configuration. A bare `scan` still reports loss.

The model retains one completed SIB12 map across loss. A serving
observation can reuse it when the PLMN, value tag and scope match.
Area-scoped entries match the area ID across cells. Cell-scoped entries
require the same cell. A successful confirmation restarts the three-hour
reuse interval. Expiry is checked when observations arrive and limits
future reuse. It does not by itself revoke an applied map. A change of
cell, network, area or tag clears an incomplete assembly. The scenario's
femtosecond clock cannot span three hours, so choose a coarser clock
for long simulations.

The [decoder](../src/rodas/cellular/Mode2Rrc.h) accepts one fixed layout
with Point A NR-ARFCN 792000, 15 kHz spacing, 20 resource blocks and
two ten-block subchannels starting at zero. One normal transmit pool
supplies a 10–160 bit time map. The configured frequency in Hz labels
the scenario carrier and drives the link budget independently of the
encoded Point A. The model performs no spectrum placement check. The
serving observation supplies cell identity and suitability directly.
The profile omits radio channel wrappers, transaction acknowledgments
and handover target receive pools.

### Receive monitoring and exceptional resources

An encoded SIB12 may include a receive pool and an exceptional transmit
pool alongside the normal transmit pool. The receiver maps its own
bitmap onto physical slots using the same exclusions as the transmitter.
When a slot falls outside the receive map, the trace reports `monitored=0`
and neither SCI stage nor data is decoded. All three stations share
the receive configuration. If the receive bitmap is absent, the model
retains its original behavior of monitoring every transmit opportunity.

The [monitoring fixture](../../../tests/misc/cellular/check_pool_monitoring.py)
illustrates why the maps are separate. A dedicated setup moves transmission
from slot residue 4 to residue 6. The broadcast receive map still includes
only residues 4 and 8. The transmitter can schedule the frame at 716 ms,
but the destination misses it. When a later SIB12 changes the receive
map to residue 6 alone, the dedicated transmission at 1316 ms reaches
the destination and the common transmission at 1414 ms misses it.

After selecting a serving cell, use `sensing unavailable` and
`sensing available` to report normal-pool sensing readiness. The default
is available. While unavailable, the selector uses the common exceptional
pool if configured and otherwise blocks transmission. With an active
dedicated pool, fallback also requires `sl-UE-SelectedConfig-r16` setup.
The decoder accepts setup with all optional fields absent. It draws a slot
and subchannel uniformly from the eligible exceptional opportunities,
subject to capacity and deadline. It bypasses sensing exclusions, the
preference index, periodic reservations and late checks. When normal
sensing returns the selector uses the dedicated map if still configured,
otherwise the common map. Readiness is an external input. The model
does not estimate it from measurement history.

Connection events use the same `networkObservation` input. The shared
selector starts idle. The following transitions model the effect of
selected connection events on the time maps. They omit RRC timers
and control plane message exchange.

| Input | Prior state | Result |
| --- | --- | --- |
| `connection establish` | Idle | Establishing |
| `connection resume` | Inactive | Resuming |
| `connection reject` | Establishing or resuming | Returns to idle or inactive respectively |
| `rrc 1 HEX` | Serving cell 1 selected | Connected, with the supplied dedicated setup or release |
| `connection suspend` | Connected | Inactive, dedicated override cleared |
| `connection release` | Connected | Idle, dedicated override cleared |

The direct RRC input can represent an already established connection.
Releasing the dedicated pool inside that message leaves the connection
active. Changing serving cell or PLMN returns the model to idle with
sensing available. Submit updates between slot transactions.

## From control information to delivery

The pool resolves all same-slot transmissions together. At each receiver, a free-space link budget converts the slot-end distance to received power, and the sum of co-channel interference and configured noise determines the signal-to-interference-plus-noise ratio (SINR). Half-duplex radios miss reception during any slot in which they transmit. Otherwise, separate thresholds govern first-stage SCI on PSCCH, second-stage SCI on PSSCH, and the payload. A first-stage SCI decode feeds the reservation history even if the second stage or the payload fails. The received power normalized to one subcarrier models the reference-signal power used for sensing. A configurable extra loss between source and competitor can hide those stations from each other while both remain audible to the destination. [TS 38.211 §8][38.211] [TS 38.212 V16.14.0 §§8.3–8.4][38.212] [TS 38.214 §8.4.2.1][38.214]

In the broadcast runs, every listening radio that decodes the data receives its own copy of the encoded warning. In the unicast run, second-stage SCI decode enables feedback from the addressed receiver. The pool places a feedback transmission on the first logical PSFCH occasion at least the configured minimum gap after the data slot. ACK ends the transmission, while NACK or absent feedback can trigger one retry within the original delay budget. As an idealized Chase-combining approximation, the data decoder adds the linear SINRs of attempts for which the second-stage SCI was decoded. A successful retransmission following a missed ACK produces one application delivery. The profile uses one HARQ process per sender, assigns feedback resources by the data subchannel, and selects a retry after feedback. Release 16 also defines reserved retransmission resources, PSFCH resource mapping and HARQ procedures beyond this approximation. [TS 38.213 V16.11.0 §16.3][38.213] [TS 38.321 §§5.22.1.2–5.22.1.3][38.321]

The existing DENM gate preserves the encoded payload, with a configured byte allowance for the transport block and bearer overhead. The profile assumes a block capacity and uses power thresholds for decode. Packet error rates and field performance would require a calibrated radio model with MCS-dependent transport blocks, channel coding and propagation effects such as fading and antenna patterns. A full protocol stack would also model RRC signaling, PC5 addressing and service establishment, and QoS mapping. [TS 23.287 V16.5.0 §§5.2.1 and 5.4.1][23.287] [TS 38.214 §§8.1.2–8.1.3][38.214] [TS 38.331 V16.21.0 `SL-ResourcePool` and `SL-SDAP-Config`][38.331]

## Read the evidence

At each transmission, `attempts` and `transmissionSlot` report the event and physical slot. `overlap` records co-channel occupancy even when the desired signal survives interference. `controlDecoded`, `secondStageDecoded`, `dataDecoded` and `sinr` record separate receiver outcomes. `feedback` uses −1 for absent or undecodable feedback, 0 for NACK and 1 for ACK. The `delivered` statistic counts delivery to a sender's configured target. In broadcast, the textual trace also records deliveries to other listeners. The event marked `mode2 selected` carries a packet tree ID to follow through the transmission, reception, feedback and delivery records.

The independent [log replay](replay.py) rebuilds the pool grid and candidate sets and calculates the receive outcomes from the traced geometry. Use the same profile settings as the logged run. The separate [candidate calculation](candidate_filter.py) supplies an exact threshold-equality example without log rounding.

```sh
python3 ../../sidelink/replay.py Pc5.log
python3 ../../sidelink/replay.py Pc5Collision.log --bitmap 1 --data-threshold-db 10
python3 ../../sidelink/replay.py Pc5Orthogonal.log --bitmap 1 --data-threshold-db 10
python3 ../../sidelink/replay.py Pc5Harq.log --data-threshold-db 100
```

## Compare with published 5G-LENA sensing fixtures

5G-LENA NR-v5.4 with ns-3.49 provides Mode 2 sensing, semi-persistent scheduling and PSCCH/PSSCH traces when compiled with `NR_SIDELINK`. The `v5.4` tag resolves to commit `d69b728da75e9be36a2f25f9e141106fef78ecf6`. The published checks in its `nr-sl-sensing` suite supply two independent expectations for the RODAS trace. 5G-LENA injects synthetic receive and transmit history using 0.25 ms slots and a TDD pool. The comparisons below reproduce the individual exclusion conditions in 1 ms RODAS slots using actual transmissions. [5G-LENA features][5g-lena] [5G-LENA NR source][5g-lena-source] [5G-LENA sensing tests][lena-sensing-tests]

| Published check | RODAS comparison |
| --- | --- |
| `NrSlSensingTestCase`, one-subchannel branch. Fifteen resources remain and each starts above subchannel 0 when SCI occupies subchannel 0 throughout the corresponding sensing interval. | The competitor sends on subchannel 0 in slots 712, 716, …, 768. From 30 initial choices at the 810 ms selection, the source reports 15, all on subchannel 1 in slots 812, 816, …, 868. |
| `NrSlSensingTransmitHistoryTest`. A transmission 100 ms earlier removes every candidate at the corresponding future slot. [5G-LENA transmit-history assertion][lena-history-test] | The source transmits in slot 712 and exhausts its grant. Its fresh selection at 810 ms reports 20 of 22 resources, excluding both subchannels in slot 812. |

These are comparisons against published test assertions. The [live comparison](reference/README.md) runs the pinned selector on RODAS observations. The [follow-up](../../../tests/reports/conformance/pc5-followup.md) compares multiple numerologies and feedback occasions. A paired end-to-end radio run with matched propagation, decoding and retransmission behavior remains open.

To reproduce the two RODAS inputs, run the following from the braking example directory. Setting the number of Uu UEs to zero keeps the PC5 inputs and removes unrelated UE processing.

```sh
rodas --release --simu5g -u Cmdenv -c Pc5Collision -r 0 \
    --cmdenv-express-mode=false --sim-time-limit=870ms '--*.numUe=0' \
    '--*.middle.brake.brakeTime=710ms' '--*.middle.brake.repetitionInterval=4ms' \
    '--*.middle.brake.repetitionDuration=60ms' '--*.pool.dataSinrDb=2' \
    '--*.pool.poolBitmap="1000"' '--*.pool.selectionEndSlots=59' \
    '--*.pool.packetDelayBudget=70ms' '--*.pool.rsrpThresholdDbm=-128' > sensing.log 2>&1
rodas --release --simu5g -u Cmdenv -c Pc5 -r 0 \
    --cmdenv-express-mode=false --sim-time-limit=830ms '--*.numUe=0' \
    '--*.front.brake.brakeTime=310ms' '--*.front.brake.repetitionInterval=100ms' \
    '--*.front.brake.repetitionDuration=600ms' '--*.pool.poolBitmap="1"' \
    '--*.pool.sourcePreference=0' '--*.pool.reselectionCounter=5' > history.log 2>&1
python3 ../../sidelink/replay.py sensing.log --bitmap 1000 --rsrp-threshold-db -128
python3 ../../sidelink/replay.py history.log --bitmap 1
rg 'mode2 filter tx=source now=810' sensing.log history.log
```

[23.287]: https://www.etsi.org/deliver/etsi_ts/123200_123299/123287/16.05.00_60/ts_123287v160500p.pdf
[38.211]: https://www.etsi.org/deliver/etsi_ts/138200_138299/138211/16.09.00_60/ts_138211v160900p.pdf
[38.212]: https://www.etsi.org/deliver/etsi_ts/138200_138299/138212/16.14.00_60/ts_138212v161400p.pdf
[38.213]: https://www.etsi.org/deliver/etsi_ts/138200_138299/138213/16.11.00_60/ts_138213v161100p.pdf#page=173
[38.214]: https://www.etsi.org/deliver/etsi_ts/138200_138299/138214/16.11.00_60/ts_138214v161100p.pdf
[38.300]: https://www.etsi.org/deliver/etsi_ts/138300_138399/138300/16.21.00_60/ts_138300v162100p.pdf
[38.321]: https://www.etsi.org/deliver/etsi_ts/138300_138399/138321/16.13.00_60/ts_138321v161300p.pdf
[38.331]: https://www.etsi.org/deliver/etsi_ts/138300_138399/138331/16.21.00_60/ts_138331v162100p.pdf
[5g-lena]: https://5g-lena.cttc.es/features/#sidelink
[5g-lena-source]: https://gitlab.com/cttc-lena/nr
[lena-sensing-tests]: https://gitlab.com/cttc-lena/nr/-/blob/d69b728da75e9be36a2f25f9e141106fef78ecf6/test/sidelink/nr-sl-sensing-test.cc#L316
[lena-history-test]: https://gitlab.com/cttc-lena/nr/-/blob/d69b728da75e9be36a2f25f9e141106fef78ecf6/test/sidelink/nr-sl-sensing-test.cc#L467

## Optional capacity and decoding profile

With `resourceCapacityEnabled`, the scheduler checks the candidate slot's feedback reservation and `dataMcs` against a ten-PRB transport block table. A 62-byte request at MCS 5 skips a 60-byte feedback slot but fits the next 92-byte slot. At MCS 6 it fits the earlier slot. Independently, `mcsDecoderEnabled` selects an MCS-dependent threshold for the accumulated linear SINR. Both options default to false. The [capacity comparison](../../../tests/reports/conformance/pc5-27.md) gives the 5G-LENA query, assumptions and observed retry behavior. Other allocations and a calibrated error model remain open.

The three-station profile accepts restricted `SL-ResourcePool-r16` UPER inputs for one or two ten-PRB subchannels. An optional starting resource block is recorded as metadata. Service admission can use a per-receiver list and a response delay that consumes the original packet budget. Receivers use decoded fields from a fixed TS 38.212 information-bit layout. The [5G-LENA simulator header comparison](../../../tests/reports/conformance/pc5-28.md) remains available separately. See [the SCI, pool and admission experiments](../../../tests/reports/conformance/pc5-29.md) for field widths, timing boundaries and the limits of this model.
