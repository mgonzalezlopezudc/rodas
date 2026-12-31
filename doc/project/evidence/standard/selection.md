# Edition selection for the assessment matrix

The [ACF gateway](#acf-gateway) assessment uses IEEE 1722-2025 and the
[PC5 selector](#pc5-autonomous-resource-selection) uses 3GPP TS 38.300
V16.21.0. Both editions have [requirement rows](index.md). The
[applicability register](applicability.csv) explains how the remaining
pinned editions without rows relate to the selected profiles. The
[six missing originals](missing-sources.csv) remain separate. Their
publisher records identify the editions, but the project still needs
the full texts to check the cited requirements.

The [ETSI schema review](#etsi-its-schema-dependencies) distinguishes the
published module versions from comments in the files. The [TSN review](#tsn-reference-applicability)
and [NGV review](#ngv-ack-duration-and-ngv-sig-crc) identify which
amendments affect these profiles. A supporting reference can explain a
field or a procedure without extending the assessment to a new profile.

## ACF gateway

Use [IEEE 1722-2025](ieee/1722-2025/sources.csv) for the current gateway
assessment. Figure 60 in §9.3.1 describes the version 0 Time-Synchronous
Control Format (TSCF) header. Table entries in §9.4.1.2 and Figure 65 in
§9.4.3.1 identify the type 1 ACF_CAN record with a five-bit bus identifier.
These match the format in [AcfCan.cc](../../../../src/rodas/applications/automotive/gateway/AcfCan.cc).
The selection leaves version 1 and ACF_CAN_V2 outside this assessment.
It does not establish which edition the peer library targeted.

The [Open1722 comparison](../../../../tests/unit/AcfCan_1.test) checks a
three-byte Classical CAN payload and a batch that adds a 12-byte CAN FD
payload. Under §9.4.1.3 and §9.4.3.2 the first record needs one zero pad
byte. Its 16-byte header and padded data occupy five quadlets. The second
record occupies seven, so the batch carries 48 bytes after the TSCF header.
The comparison checks the encoded bytes and recovered fields. It leaves
sequence progression, timestamp semantics and other listener inputs open.

### Reserved fields on reception

Section 3.3 requires the talker to clear reserved fields and the listener
to ignore them. For example, setting byte 16 to 1 in the single-record
vector changes only a reserved header field. At revision `806533e7`, the
decoder rejected that input and the fixture expected rejection of the
same mutation in the mixed batch.

[Review 73](../../../../tests/reports/black-box/73/README.md) checks
each of the 57 reserved header bits and six reserved bits per record in
a mixed two-record batch, individually and together. The revised decoder
preserves the batch metadata and both records. The [listener assessment](ieee/1722-2025/requirements.csv)
covers that codec observation. Gateway delivery with reserved bits set
and other combinations remain open.

## ETSI ITS schema dependencies

**CPM uses Common Data Dictionary (CDD) V2.1.1.** ETSI TS 103 324
V2.1.1 §2.1 reference [3] specifies that edition, and §7.2 uses it for the
ITS PDU header. All five Annex A modules import the CDD with ASN.1 object
identifier version 3.1. The archived CDD file matches the digest in
TS 102 894-2 V2.1.1 Table B.1. The CPM mode of
`examples/automotive/wire_vectors.py` compiles this file and the five CPM
modules. Its Pycrate adaptations remove selected presence and value
restrictions, so the resulting vectors support the encoding of the chosen
values. [TS 103 324 V2.1.1, §2.1](https://www.etsi.org/deliver/etsi_ts/103300_103399/103324/02.01.01_60/ts_103324v020101p.pdf#page=6) ·
[CPM ASN.1 modules](https://forge.etsi.org/rep/ITS/asn1/cpm_ts103324/-/tree/v2.1.1/asn) ·
[TS 102 894-2 V2.1.1, Table B.1](https://www.etsi.org/deliver/etsi_ts/102800_102899/10289402/02.01.01_60/ts_10289402v020101p.pdf#page=11)

**VAM uses the published V2.4.1 module and CDD commit `60799344`.**
The `Draft V0.0.4_2.2.1` comment is historical. The archived file, the
Forge `v2.4.1` file and TS 103 300-3 V2.4.1 Table A.1 have the same digest,
and the module's object identifier ends in version 3.2. Its actual import
requests CDD object identifier version 4.1 with successors, which matches
the pinned submodule at `607993448648f50b75312c8fca777f0de67b7ad7`. The
comment naming CDD V2.1.1 differs from the import. `_scripts/generate-vam.py`
checks both file digests, and `tests/protocol/itsg5/vam_vectors.py` uses that
same schema pair for the cyclist, pedestrian, rectangular cluster and
combined optional-container vectors. These cases exercise message encoding
and decoding. The combined vector uses cluster operations together to
exercise their layout. [TS 103 300-3 V2.4.1, Table A.1](https://www.etsi.org/deliver/etsi_ts/103300_103399/10330003/02.04.01_60/ts_10330003v020401p.pdf#page=44) ·
[VAM ASN.1 file](https://forge.etsi.org/rep/ITS/asn1/vam-ts103300_3/-/blob/v2.4.1/VAM-PDU-Descriptions.asn) ·
[Pinned CDD snapshot](https://forge.etsi.org/rep/ITS/asn1/cdd_ts102894_2/-/blob/607993448648f50b75312c8fca777f0de67b7ad7/ETSI-ITS-CDD.asn)

**The two DSRC regional modules support the TS 103 301 V2.3.1
vector generators.** Tables A.7 and A.8 identify the archived
`DSRC-region` and `DSRC-addgrp-C` files by digest. `DSRC-region` maps
the European Group C identifier (3) to eligible payload types. For
example, it maps MAPEM's `MapData` and lane extensions, SPATEM's
`IntersectionState` and `MovementEvent`, SREM's `RequestorDescription`
and SSEM's `SignalStatusPackage`. `DSRC-addgrp-C` defines the corresponding
extension payloads. The MAPEM/SPATEM generator pins both modules by digest,
and the SREM/SSEM generator compiles both modules. The original controls omit
`RegionalExtension` values. The `region` in a MAPEM or SPATEM intersection
reference identifies its road regulator. [TS 103 301 V2.3.1, Tables A.6–A.8](https://www.etsi.org/deliver/etsi_ts/103300_103399/103301/02.03.01_60/ts_103301v020301p.pdf#page=38) ·
[DSRC regional schema](https://forge.etsi.org/rep/ITS/asn1/is_ts103301/-/tree/release2_v2.3.1)

[Review 77](../../../../tests/reports/black-box/77/README.md) adds six Group C payloads to those four message types. All four controls round-trip, while the decoder rejects each extended example. This establishes a codec limitation. The standard supplies the schemas and encoding rules, without making rejection the expected outcome of these checks.

The infrastructure imports name CDD object identifier version 4.1 with
successors. The MAPEM/SPATEM generator resolves those imports with
the release submodule at `15bcccb09717f7767929a983d36f9963659171df`,
whose bytes match the archived CDD V2.4.1, object identifier version 4.3.
The SREM/SSEM generator explicitly loads that same V2.4.1 archive file.
[Infrastructure release](https://forge.etsi.org/rep/ITS/asn1/is_ts103301/-/tree/release2_v2.3.1) ·
[Infrastructure CDD snapshot](https://forge.etsi.org/rep/ITS/asn1/cdd_ts102894_2/-/blob/15bcccb09717f7767929a983d36f9963659171df/ETSI-ITS-CDD.asn)

## PC5 autonomous resource selection

3GPP TS 38.300 V16.21.0 (Release 16) supplies a system-level requirement for the modeled Mode 2 selector. Section 5.7.2 assigns the resource decision to the transmitting user equipment (UE). Sections 16.9.3.1 and 16.9.3.3 allow autonomous transmission both inside and outside coverage and specify how the UE obtains the pool. Outside coverage it uses preconfiguration. Inside coverage it obtains the pool through broadcast system information or dedicated signalling. TS 38.214 §8.1.4 and TS 38.321 §5.22.1 specify the separate candidate and grant procedures. [TS 38.300 V16.21.0, pp. 38 and 135–136](https://www.etsi.org/deliver/etsi_ts/138300_138399/138300/16.21.00_60/ts_138300v162100p.pdf)

The RODAS sender selects a slot and subchannel from a pool supplied before transmission. With the number of infrastructure UEs set to zero, `pc5-window` checks at the slot-810 request the exact candidate pairs and the selected resource or drop as the configured bitmap and budget change. A separate `pc5-28-001` fixture checks the candidate counts after decoding two restricted pool configurations. These observations cover the autonomous decision using a modeled preconfigured pool. The [provisioning assessment](../../../../tests/reports/conformance/pc5-provisioning.md) identifies six partial assessments. [Receive monitoring and exceptional selection](../../../../tests/reports/black-box/102/README.md) use separate time maps and scripted sensing availability. [Encoded pool provisioning](../../../../tests/reports/black-box/97/README.md) covers a single normal transmit pool and stored area validity. [Decoded observations](../../../../tests/reports/black-box/93/README.md) distinguish inter-carrier provisioning from coverage and exercise tag changes during bitmap assembly. [Scripted transitions](../../../../tests/reports/black-box/88/README.md) check continuity while the next time pool is acquired. [Mode 2 model](../../../../integrations/simu5g/sidelink/model.md) · [Slot-810 fixture](../../../../tests/misc/cellular/check_window.py) · [Pool provisioning fixture](../../../../tests/misc/cellular/check_pc5_28.py)

## NGV ACK duration and NGV-SIG CRC

The NGV assessment excludes IEEE 802.11be-2024 for two next-generation vehicular behaviors. The amendment adds extremely high throughput (EHT) MAC and PHY procedures in Clauses 35 and 36 to IEEE 802.11-2024 as amended by IEEE 802.11bh-2024. Its Duration/ID edits in §9.2.5.2 cover transmission-opportunity protection and MU-RTS triggers. The RODAS scenario uses a legacy individually addressed transmission and its immediate ACK. IEEE 802.11-2024 still governs the §31.2.1 substitution and its §9.2.5.6–7 response rules. The 2 µs interpretation relies on the title of the control-response rule cited in IEEE 802.11bd-2022. In the 2024 base, §9.2.5.6 carries that title, while §31.2.1 still cites §9.2.5.7. [IEEE 802.11be-2024, pp. 127–128 and 484](ieee/802.11be-2024/sources.csv) · [IEEE 802.11-2024, pp. 712–713 and 4776](https://standards.ieee.org/ieee/802.11/10548/) · [IEEE 802.11bd-2022, p. 61](ieee/802.11bd-2022/sources.csv) · [RODAS ACK interpretation](../../../../tests/reports/conformance/wireless.md#radio-112--ngv-responder-ack-durationid)

The modeled NGV-SIG cyclic redundancy check (CRC) covers B0–B13 and is transmitted in B14–B17. IEEE 802.11-2024 Table 32-10 delegates the computation to §27.3.11.7.3 with length parameter `L = 13`. The EHT U-SIG and EHT-SIG definitions in §§36.3.12.7–8 refer to that clause for the polynomial in their own fields. They leave the base CRC clause and NGV-SIG table intact. The amendment therefore supplies no NGV serial-bit-order clarification. [IEEE 802.11-2024, pp. 4216 and 4810](https://standards.ieee.org/ieee/802.11/10548/) · [IEEE 802.11be-2024, pp. 758 and 773–774](ieee/802.11be-2024/sources.csv) · [RODAS CRC interpretation](../../../../tests/reports/conformance/clarifications.md#ngv-sig-crc-order--radio-121)

## TSN reference applicability

The automotive bridge and end-station assessment uses IEEE 802.1DG-2025. The timing experiments select IEEE 802.1AS-2020 for generalized Precision Time Protocol (gPTP), and the stream reliability experiments select IEEE 802.1CB-2017 for Frame Replication and Elimination for Reliability (FRER). IEEE 802.1DG Clause 2 limits a dated reference to the cited edition. Its §1.5 places conformance requirements in Clause 5, so the annexes explain those requirements and their implementation context. [Assessment register](../../../../tests/reports/conformance/vehicle.csv) · [IEEE source pins](index.md)

| Edition | Applicability | Clause, basis and evidence limit |
| --- | --- | --- |
| IEEE 1588-2019 | Supporting | IEEE 802.1AS-2020 §8.5.2.2 imports the PTP clock identity from §7.5.2.2 (PDF p. 87), and §10.6.3.3.1 references §16.2 and Table 52 for Path Trace (PDF pp. 230 and 281–283). The path-trace experiment observes ordered clock identities and qualification in gPTP. IEEE 802.1DG Annex D.5 also lists IEEE 1588 as an alternative timing mechanism. The fixtures select gPTP and leave separate PTP profiles outside the assessment. |
| IEEE 802-2014 | Supporting | IEEE 802.1DG Clauses 2–3 and Annex C.2 use the IEEE 802 meanings of bridge, end station and station. IEEE 802 §§5.2–5.3 (PDF pp. 30–33) describe the end-station reference model and LAN interconnection. The bridge and endpoint fixtures exercise roles under IEEE 802.1DG Clause 5. Their observations establish selected behaviors within those roles. |
| IEEE 802.1AC-2016 | Supporting | Sections 11.1 and 13.1 (PDF pp. 27 and 33) define the Internal Sublayer Service (ISS) unit-data primitives and their Ethernet mapping. IEEE 802.1DG Annex D.11.1 places bridge ingress identification on `M_UNITDATA.indication` and cites §12.2, which specifically describes data transformation for media using LLC-based protocol discrimination (LPD). Annex D.2 cites §13.1 for default priority. The Ethernet fixtures observe tags, indexed gates and delivered payloads. The full set of ISS parameters and transformations requires separate observations. |
| IEEE 802.1AE-2018 | Excluded | IEEE 802.1DG §§5.4.2(d) and 5.5.3(d) make MAC Security (MACsec) optional and point to IEEE 802.1AE, including §11.4 (PDF p. 91) for VLAN-aware bridges. The end-station declarations leave MACsec unselected, and the assessed bridge fixtures operate without MACsec. |
| IEEE 802.1AS-2020/Cor 1-2021 | [Direct](ieee/802.1as-2020-cor1-2021/requirements.csv) | The corrigendum corrects Sync interval transition text and its state diagram (§§10.2.5.17 and 10.3.18.3, PDF pp. 19 and 22–23) and supplies corrected media-dependent state diagrams (§§11.2.1 and 11.2.19.4, PDF pp. 27–29). It leaves the cited §§10.7.3.1 and 11.5.2.3 text intact. Fixed-role receipt expiry and selected-link peer-delay samples cover narrower behavior than the corrected state machines. |
| IEEE 802.1ASdm-2024 | [Direct](ieee/802.1asdm-2024/requirements.csv) | The amendment adds hot standby in Clause 18 (PDF p. 142 onward), using two statically configured gPTP domains, disabled clock election and per-instance synchronization status. The single-domain selection experiment and dual-domain failover regression leave those state machines unassessed. The amendment also adds a 2–255 range to the per-port `syncReceiptTimeout` in §10.7.3.1 (PDF p. 81) and revises the peer-delay computation in §11.2.19.3.4 (PDF pp. 100–101), both of which overlap the base assessment. |
| IEEE 802.1ASdn-2024 | Excluded | Section 5.4.2(k)(4) (PDF p. 17) invokes the Clause 17 YANG model (PDF p. 19 onward) when YANG is supported with a remote management protocol. The timing fixtures use simulator parameters and observe gPTP packets and clock signals. The profile does not select remote YANG configuration or state reporting. |
| IEEE 802.1ASdr-2024 | Supporting | Sections 10.3 and 10.7.3.1 (PDF pp. 55 and 85–86) align the names for timing roles and the clock selection algorithm, including `timeTransmitter`, `timeReceiver` and BTCA. The terminology revision leaves both the meaning of receipt expiry and its default of three Sync intervals intact. |
| IEEE 802.1BA-2021 | Supporting | IEEE 802.1DG §7.3 refers to IEEE 802.1BA §6.6 (PDF pp. 26–27) for the use of packet size and interpacket gap in credit-based shaper latency calculations. The fixtures assess automotive shaping under IEEE 802.1DG and IEEE 802.1Q. IEEE 802.1DG Station Requirements B and the AVB Stream Reservation class B describe different things. The AVB profile and its latency targets have no separate assessment. |
| IEEE 802.1CB-2017/Cor 1-2026 | Supporting | The corrigendum adds the management-defined unmatched handle (§6.2), explains location of the IP EtherType after intervening tags (§6.7), and notes that handle zero can identify a known stream (§9.1.1.1). These changes appear on PDF pp. 14–15. These changes inform future identification vectors. The corrigendum leaves the Clause 7–8 recovery procedures intact, and the current automotive profile cites IEEE 802.1CB-2017. |
| IEEE 802.1CBdb-2021 | [Direct](ieee/802.1cbdb-2021/requirements.csv) | IEEE 802.1DG Clause 2 and Annex D.11.3 use the amendment to explain identification mask coverage. IEEE 802.1CBdb §§6.8 and 9.1.6 (PDF pp. 20–21 and 31) define the optional passive mask-and-match function and its management. The configured UDP selectors establish specific paths and do not exercise mask coverage across MAC addresses, a VLAN tag, selected IP fields and transport ports. The amendment also changes recovery in §§7.4.3.4–7.4.3.5 (PDF pp. 22–26). Current FRER results cover selected history sizes and path delays. |

The evidence includes fixed-role Sync receipt expiry, handover among candidate ports and attribution of a peer-delay sample to its selected port. The stream tests distinguish delivered payload lengths at indexed gates and compare redundant copies across configured paths. These observations bound what the edition references can support. [Timing boundaries](../../../../tests/reports/conformance/tsn-next.md) · [Clock handover](../../../../tests/reports/conformance/clock-30.md) · [End-station declarations](../../../../tests/reports/conformance/pcs-28.md) · [Stream identification and scaling](../../../../tests/reports/conformance/tsn-29.md)

The [amendment assessment](../../../../tests/reports/conformance/tsn-amendments.md) records separate results for the three directly assessed editions. With vector recovery enabled, the zonal fixture accepts a forward gap equal to the history length and shows recovery after a timeout. Mask-based identification, match recovery and Signaling-driven Sync slowdown remain missing. Receipt expiry and peer delay have partial evidence. The profile leaves hot standby unselected.
