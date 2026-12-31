# TSN stream identification, recovery and timing amendments

[Review 101](../black-box/101/README.md) sends nine frames through an Ethernet MAC. Five reach the destination because recovery keeps separate histories for two compound streams that reuse sequence numbers. The four duplicate events are counted in aggregate. A comparison with only the latest number in each stream could also pass.

[Review 96](../black-box/96/README.md) supplies R-tag bytes after the tag protocol identifier. A packet at 12 ms arrives after the same-time reset at default priority. This ordering is a simulator convention. A separate trace checks the 16-bit wrap through decoding.

[Review 92](../black-box/92/README.md) checks a 65535 to 0 transition at the numbered merger input. Duplicate and rogue discards postpone the Individual reset to 29 ms. The shared controls reset at 12 and 23 ms. The probe observes aggregate discard categories and sends no frame at a reset deadline.

The automotive assessment uses IEEE 802.1DG-2025. Its dated references
select IEEE 802.1CB-2017 for Frame Replication and Elimination for
Reliability (FRER) and IEEE 802.1AS-2020 for generalized Precision Time
Protocol (gPTP). The assessment below treats amended behaviors as
separate targets. The source review traces RODAS revision `806533e7` and
the prepared extended INET tree `39544ff9c850f9cfde76c44488a152466a370540`
based on `413f502e0db5d3bb6f1e8c37e8776fc2a9fea551`. The public INET links
refer to the comparison checkout at `c2d59cfea2`. Observations attributed
to earlier RODAS runs come from their linked reports. Page numbers count
from the PDF cover. [Edition
selection](../../../doc/project/evidence/standard/selection.md#tsn-reference-applicability) ·
[Dated profile assessments](vehicle.csv)

## Automotive ingress mask-and-match

IEEE 802.1DG-2025 §5.5.1(b) requires end-station identification on ingress
from the physical-interface side, as defined by IEEE 802.1CB-2017
§9.1.1.5. Section 5.6(d) requires ingress identification for bridges
claiming Station Requirements A. Informative Annex D.11.3 explains the
mask coverage for these roles, including MAC addresses, one VLAN tag,
IPv6 addresses, DSCP and Next Header, the IPv4 Protocol field, and TCP
and UDP ports. IEEE
802.1CBdb-2021 §6.8 defines the passive frame-level function that can
supply this coverage. It applies bitwise masks to the source and
destination MAC addresses and to the first configured octets of the MAC
service data unit (MSDU). It compares the result with configured values,
assigns a stream handle to a matching ingress frame and preserves its
other parameters. It discards the handle when a frame is passed down
the stack. Under §9.1.6.5 an MSDU shorter than the configured mask
length fails identification. Section 9.4.1 defines a separate maximum
per port. [IEEE 802.1DG-2025 source, pp. 21–22 and 49](../../../doc/project/evidence/standard/ieee/802.1dg-2025/sources.csv) ·
[IEEE 802.1CB-2017 source, §9.1.1.5](../../../doc/project/evidence/standard/ieee/802.1cb-2017/sources.csv) ·
[IEEE 802.1CBdb-2021 source, pp. 20–21 and 31–32](../../../doc/project/evidence/standard/ieee/802.1cbdb-2021/sources.csv)

The exercised INET decoder sets a stream name on the first rule whose
configured expression and exact field selectors match. The TSN29
end-station fixture selects by UDP destination port. Its mismatch case
requires no samples at the client's indexed gate while the 110-byte
payload still reaches the sink (`python-tsn29-02`). The 128-, 192- and
256-path bridge cases check distinct lengths at indexed gates and their
sinks (`python-tsn29-04`, `bridge30-scale`). A decoder that only matched UDP
ports could pass these checks. The assessed paths expose no configured
MAC and MSDU mask interface or observable stream handle for an arbitrary
byte mask. [INET decoder](https://github.com/mgonzalezlopezudc/inet/blob/c2d59cfea23e99c76079d46963f67b2ab1847095/src/inet/protocolelement/redundancy/StreamDecoder.cc#L45-L117) ·
[Endpoint mismatch assertion](../../misc/automotive/check_tsn29.py#L37-L44) ·
[Bridge path and VLAN observations](tsn-29.md) · [Larger bridge cases](tsn-30.md)

A discriminating fixture would hold the payload and port constant while
flipping one selected and one ignored bit at a time. For example, a mask
on the VLAN TPID and VID can ignore changes to PCP and DEI while a VID
bit flip takes the unknown-stream path. Apply the same control to MAC
address bits, selected IP fields and both transport ports. Observe the
handle and unchanged frame at the identification boundary on each selected
ingress port, including a short MSDU and a frame with no matching rule.
The base §6.2 already describes passage with null metadata for an unknown
stream. A separate assessment under IEEE 802.1CB-2017/Cor 1-2026 would
verify the management-defined unmatched handle and allow zero as a
known-stream handle. [IEEE 802.1CBdb-2021 source, §9.1.6.7](../../../doc/project/evidence/standard/ieee/802.1cbdb-2021/sources.csv) ·
[IEEE 802.1CB-2017/Cor 1-2026 source, pp. 14–15](../../../doc/project/evidence/standard/ieee/802.1cb-2017-cor1-2026/sources.csv)

## Amended FRER recovery

[Review 87](../black-box/87/README.md) extends the forward-gap experiment with a delayed secondary path. When the primary path loses sequence 1, the bridge receives that number one or two positions late. At history length two the older of these arrivals is outside the window. Increasing the history to three admits it. Assigning a separate recovery instance to each member instead passes both initial copies of sequence 0.

In IEEE 802.1CBdb-2021 §7.4.3.4, vector recovery uses a signed modular
sequence-number difference `delta` from the recovery reference. For
history length `H`, the corrected range is `-H < delta <= H`. An unseen
number within that window can pass out of order. An already seen number
is a duplicate, and an out-of-window number is a rogue. The first
numbered frame after reset seeds recovery. A forwarded frame reloads
the timer. The amended pseudocode also reloads on numbered duplicates
and rogues for Individual recovery (§7.5), which serves one member
stream. Section 7.4.3.5 instead defines its own match algorithm, whose
numbered-frame test compares with the last accepted number. A numbered
match is discarded and reloads the timer under Individual recovery.
Its tagless branch forwards without updating the reference or reloading
the timer. [IEEE 802.1CBdb-2021 source, pp. 22–26](../../../doc/project/evidence/standard/ieee/802.1cbdb-2021/sources.csv)

The RODAS zonal `Replication` configuration uses INET's default
`StreamMerger`, which retains a bounded list of accepted sequence numbers.
The capture checker compares both tagged copies and the recovered client
payload through either path cut or a 12 ms delay (`tsn36-select`,
`tsn36-merge`). The release control passed all five cases, delivering 13
wheel events with both links available, either single cut, or the delayed
secondary path. Cutting both links left six events on each capture. A
recent-number list can produce those results while still accepting an
unseen rogue or retaining entries through idle time. The capture supplies
no isolated match-algorithm evidence. A numbered trace
`A, A, B, A` before expiry would distinguish match recovery, which passes
the final `A`, from a recent-number list that still remembers it. Replaying
duplicates around the deadline with Individual recovery enabled and
disabled would distinguish the timer rules. [Zonal configuration](../../../examples/automotive/diagnostics/zonal.ini#L105-L119) ·
[Capture assertions](../../misc/automotive/check_redundancy.py#L54-L87) ·
[INET default merger](https://github.com/mgonzalezlopezudc/inet/blob/c2d59cfea23e99c76079d46963f67b2ab1847095/src/inet/protocolelement/redundancy/StreamRelayLayer.ned#L31-L34)

The prepared INET tree provides an opt-in `VectorStreamMerger`. Its
recovery implementation and eight gate-level fixtures match the linked
comparison checkout byte for byte. With `H = 5`, the decisions fixture
requires sequence 107 to pass
after 102, then requires sequence 102 at `-H` and unseen sequence 113 at
`H + 1` to be absent from the exact output trace. The fixture verifies
those frames arrived and checks acceptance of an unseen older frame.
The `-H` frame was already seen, so its absence alone cannot distinguish
a rogue decision from duplicate rejection. Other INET fixtures cover
wraparound, ordinary and Individual recovery timeouts, tagless policies,
tick rounding and independent recovery groups. They inject decoded tags
and observe delivery, so their scope begins after wire decoding.
[INET decisions fixture](https://github.com/mgonzalezlopezudc/inet/blob/c2d59cfea23e99c76079d46963f67b2ab1847095/tests/protocol/frer/VectorRecoveryDecisions.test#L18-L94) ·
[INET Individual recovery fixture](https://github.com/mgonzalezlopezudc/inet/blob/c2d59cfea23e99c76079d46963f67b2ab1847095/tests/protocol/frer/VectorRecoveryIndividualTimeout.test#L17-L52) ·
[INET fixture catalogue](https://github.com/mgonzalezlopezudc/inet/blob/c2d59cfea23e99c76079d46963f67b2ab1847095/tests/protocol/frer/vector-recovery.md)

Review 83 exercises `VectorStreamMerger` in the same zonal topology by
explicitly overriding the merger type, setting `H = 2` and disabling
Individual recovery. The checker disables both paths at 30 ms, before
sequence 1, and restores them before sequence 2 or 3. It checks ordered
R-tags and wheel payloads on both incoming links and the corresponding
untagged payloads on the client link, each within its intended 1 ms
observation window. Release and debug produced the same results. [Checker](../../misc/automotive/check_vector_recovery.py) ·
[Black-box review 83](../black-box/83/README.md)

| Paths restored | Reset timeout | Sequences on each incoming link | Client deliveries | Rogue count | Reset count |
| --- | --- | --- | --- | --- | --- |
| 40 ms | 100 ms | 0, 2, 3, 4 | 0, 2, 3, 4 | 0 | 1 |
| 50 ms | 100 ms | 0, 3, 4 | 0 | 4 | 1 |
| 50 ms | 35 ms | 0, 3, 4 | 0, 4 | 2 | 2 |

Sequence 2 is accepted at `+H`, while sequence 3 at `+H+1` is absent
with the 100 ms timeout. The 35 ms run brackets expiry between the
arrivals of sequences 3 and 4, about 30 and 40 ms after sequence 0.
Sequence 3 is absent and sequence 4 reaches the client. The checker reads
final merger counters for passes, discards, rogues and resets. The
discard total equals the number of delivered frames, as expected from the
second copy of each delivery. These are aggregate counts, with
initialization included in the reset count. Individual discard reasons
and the exact reset instant are unobserved. The regression covers the
forward window and recovery after this gap. The [late-frame runs](../black-box/87/README.md) add the negative edge and separate Individual histories. Wraparound and match recovery remain open. [Checker assertions](../../misc/automotive/check_vector_recovery.py)

## Corrected and amended gPTP

The release timing control reproduced the existing `SyncControl`,
`SyncOutage` and `SyncStable` observations. Only `SyncOutage` reported
late wheel samples, numbered 39–42, and its sampled clock error reached
−57.5 µs. Its maximum actuation delay was 1,143.92 µs. These are
configured timing and scheduling observations from the existing setup.
[Timing experiment](../../../examples/automotive/timing-transport.md#what-happens-between-time-updates) ·
[Timing checker](../../../examples/automotive/check_timing_transport.py)

**Sync interval changes.** IEEE 802.1AS-2020/Cor 1-2021 §§10.2.5.17
and 10.3.18.3 set slowdown for a Signaling TLV that requests a longer
interval. The sender advertises the new interval while sending the
first `syncReceiptTimeout` messages at the old rate, then uses the new
rate. A faster request uses the new rate immediately. The selected INET
sender loads a fixed `syncInterval` and schedules a periodic timer.
Its receive dispatch exposes no Signaling interval transition. The
receipt-expiry fixture interrupts a link with the interval held at 125 ms.
A wire-level check needs a longer-interval request and a faster control,
then paired checks of advertised `logMessageInterval` and actual send
spacing through the transition. [IEEE corrigendum source, pp. 19 and 22–24](../../../doc/project/evidence/standard/ieee/802.1as-2020-cor1-2021/sources.csv) ·
[INET initialization and dispatch](https://github.com/mgonzalezlopezudc/inet/blob/c2d59cfea23e99c76079d46963f67b2ab1847095/src/inet/linklayer/ieee8021as/Gptp.cc#L46-L169) ·
[Receipt-expiry trace](tsn-next.md#receipt-expiry-and-recovery)

**Receipt timeout.** IEEE 802.1ASdm-2024 §10.7.3.1, applied to the
IEEE 802.1ASdr-2024 terminology, specifies a per-PTP-port interval count
of 2 through 255 and retains the default of 3. In the fixed-role
experiment, `tsn-receipt-expiry` requires loss exactly two or three 125 ms
intervals after the last completed update and restoration on the first
subsequent update. The test explicitly configures both counts. The
RODAS servo has a default of 3 and accepts any positive count. Its timer
uses simulation time after each servo update and emits a diagnostic.
A corrected profile needs per-port qualification at 2 and 255, the
unconfigured default, handling of out-of-range settings and the eligible
clock-selection response. [IEEE 802.1ASdm-2024 source, PDF p. 81](../../../doc/project/evidence/standard/ieee/802.1asdm-2024/sources.csv) ·
[Observer configuration](../../../src/rodas/clock/ObservedStepClockServo.ned#L11-L15) ·
[Observer implementation](../../../src/rodas/clock/ObservedStepClockServo.cc#L13-L47) ·
[Expiry assertions](../../misc/automotive/check_tsn_boundaries.py#L47-L72)

**Peer-delay calculation.** IEEE 802.1ASdm-2024 §11.2.19.3.4 retains
the form `D = (r * (t4 - t1) - (t3 - t2)) / 2` and specifies
`nrrPdelay` as `r`. It includes correction-field terms in the responder
timestamps and subtracts configured delay asymmetry in `t2` when the
Common Mean Link Delay Service (CMLDS) invokes the calculation. The
INET implementation uses its existing neighbor-rate estimate and raw
responder timestamps. RODAS adds selected-port attribution
(`clock30-002`), and the dual-domain experiment checks three 50 ns
samples in each configured domain (`tsn27-clock`). A calculation that
omits the amended terms can satisfy both. An independent delay oracle
needs four captured timestamps, a rate ratio derived independently of
the result, and unequal nonzero correction fields. The CMLDS case also
needs a nonzero asymmetry and a separate expected result. [IEEE
802.1ASdm-2024 source, PDF pp. 99–101](../../../doc/project/evidence/standard/ieee/802.1asdm-2024/sources.csv) ·
[INET rate and delay calculation](https://github.com/mgonzalezlopezudc/inet/blob/c2d59cfea23e99c76079d46963f67b2ab1847095/src/inet/linklayer/ieee8021as/Gptp.cc#L442-L486) ·
[Port-attribution assertions](../../../examples/automotive/backbone/check_clock30.py#L41-L53) ·
[Dual-domain delay observations](tsn-27.md)

**Hot standby.** IEEE 802.1ASdm-2024 §§18.3–18.5 require two
statically configured PTP instances with individual synchronization
status. Each receiving instance evaluates gPTP capability, Sync count,
receipt expiry and successive offset samples. The system also checks
the inter-domain offset and transition timing. In the redundant state
the primary feeds the application. When only one instance stays
synchronized, the receiving system uses that instance in the
nonredundant state. If both lose synchronization, §18.5.3.5 defines the
out-of-sync state and the retained source. The RODAS
dual-domain failover run records separate servo updates and changes
`activeClockIndex` at a scripted time (`backbone-004`). The separate
port-selection experiment chooses a source in one domain. Qualification
of the optional hot-standby system would need to observe both instance
statuses, the system state and the application time source as the
primary loses synchronization, recovers within the offset threshold,
and both instances lose synchronization.
[IEEE 802.1ASdm-2024 source, PDF pp. 143–152](../../../doc/project/evidence/standard/ieee/802.1asdm-2024/sources.csv) ·
[Scripted failover](../../../examples/automotive/backbone/failover.ini#L6-L42) ·
[Single-domain port selection](clock-30.md)
