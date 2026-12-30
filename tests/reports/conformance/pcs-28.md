# IEEE 802.1DG-2025 end-station profile declaration

The TSN27 client and server provide complementary model evidence for the automotive Ethernet end-station profile. **Neither configured endpoint has a complete affirmative Profile Conformance Statement (PCS).** The client exercises eight egress traffic classes and selected asynchronous traffic shaping (ATS) and credit-based shaping (CBS) behavior. The server exercises 64 configured ingress paths, a service data unit (SDU) size boundary and two meter rates. IEEE 802.1DG requires an end station to meet both §5.5.1 and §5.5.2. The two stations have separate answers even though they are instances of the same INET module type.

## Implementation and evidence

| Identification | Declared scope |
| --- | --- |
| Supplier and implementation | RODAS supplies the simulation fixture and its admission modules. INET supplies `TsnDevice`, the network, Ethernet and shaping components. This is a RODAS engineering declaration for the configured simulation with no vendor attestation. |
| Client | `TsnLinearNetwork.client.eth[0]`, a one-port INET `TsnDevice` acting as the UDP talker. |
| Server | `TsnLinearNetwork.server.eth[0]`, a one-port INET `TsnDevice` acting as the UDP listener. |
| Profile and options | IEEE 802.1DG-2025 end station, with mandatory SR-B assessed. Neither endpoint selects SR-D, SR-E or MACsec. The switch is fixture infrastructure and has no supplier declaration here. |
| Configuration | TSN27 `Ingress64`, `Oversize`, `CbsBurst`, `Ats` and the length and meter overrides from the review 27 checkers, plus the simultaneous three-class bursts in review 28. |
| Recorded execution | Review 27 release results used OMNeT++ 6.5.0 and INET tree `39544ff9c850f9cfde76c44488a152466a370540`. The two relevant checker files and the scenario match their archived SHA-256 values at the RODAS review 27 commit `4e12817e063f398c8fe88817cf53ab09539fc730`. |

[Scenario](../../../examples/automotive/tsn27/omnetpp.ini) · [Review 28 runs](../black-box/28/executions.csv) · [Review 27 runs](../black-box/27/executions.csv) · [Recorded inputs](../black-box/27/inputs.sha256) · [IEEE 802.1DG-2025](https://standards.ieee.org/ieee/802.1DG/7480/)

The normative source was the 2025 edition, §5 and Annex A Tables A-1 through A-7, printed pages 19–22 and 34–38. The source PDF is `8021DG-2025.pdf`, SHA-256 `6202c39038ead370903f58f7bdb70a4877df7bed71d3a6dbe586c6dd547e2a29`. The table statuses below preserve Annex A's predicates. The [item register](pcs-28.csv) contains all 58 items individually, including the 16 excluded bridge items, each item's clause reference and the evidence and limitation for each applicable entry.

Section 5.3 adds a physical-layer obligation outside the numbered Annex A rows. TSN27 configures modeled point-to-point Ethernet links at 100 Mbit/s in a bidirectional topology. That supplies topology and configuration evidence for both endpoints. IEEE 802.3-2022 PHY conformance and operation of a physical full-duplex port remain unverified.

**Yes** affirms the specific item for the stated endpoint configuration. **No** records an option absent from the scope or a mandatory capability missing in that configuration, with an exception reference in the mandatory case. **Partial** records positive evidence with an open part of the item, and **Unverified** records an open item with no discriminating observation. These two labels leave the formal affirmative box open. **N/A** identifies an inactive Annex A predicate. **Excluded** identifies the separate bridge declaration.

## End-station and conditional items

### Table A-2 · End station

| Item | Capability | Annex status | Client | Server |
| --- | --- | --- | --- | --- |
| E-SR-B | End-station SR-B | M | No (X1) | Partial |
| PCS-9 | Out-facing ingress stream identification | M | No (X1) | Partial |
| PCS-10 | At least 64 stream identification functions and supported count | M | No (X1) | Partial |
| PCS-11 | Stream filter assignment | M | No (X1) | Partial |
| PCS-12 | Maximum SDU size filtering | M | No (X1) | Partial |
| PCS-13 | ATS talker behavior on one traffic class | M | Partial | No (X2) |
| PCS-14 | Credit-based shaping on the two highest traffic classes | M | Partial | No (X2) |
| PCS-15 | Frame queuing | M | Partial | Unverified |
| PCS-16 | Eight traffic classes | M | Yes | No (X2) |
| PCS-17 | Transmission selection | M | Partial | Unverified |
| E-TimeSync | End-station time synchronization and solution details | SR-D-TimeSync:M | N/A | N/A |
| E-SR-D | End-station SR-D | O | No | No |
| E-SR-E | End-station SR-E | O | No | No |
| PCS-18 | MAC Security | O | No | No |
| PCS-19 | Ingress stream gating | O | No | No |
| PCS-20 | Ingress flow metering option | O | No | Partial |

### Table A-3 · SR-A

| Item | Capability | Annex status | Client | Server |
| --- | --- | --- | --- | --- |
| PCS-21 | Port-based VLAN classification | B-SR-A:M | N/A | N/A |
| PCS-22 | Priority Code Point decoding | B-SR-A:M | N/A | N/A |
| PCS-23 | Priority regeneration | B-SR-A:M | N/A | N/A |
| PCS-24 | Ingress stream identification | B-SR-A:M | N/A | N/A |
| PCS-25 | Bridge stream identification capacity and port count | B-SR-A:M | N/A | N/A |
| PCS-26 | Active topology enforcement | B-SR-A:M | N/A | N/A |
| PCS-27 | Port ingress filtering | B-SR-A:M | N/A | N/A |
| PCS-28 | Port egress filtering | B-SR-A:M | N/A | N/A |
| PCS-29 | Bridge frame queuing | B-SR-A:M | N/A | N/A |
| PCS-30 | Eight bridge traffic classes | B-SR-A:M | N/A | N/A |
| PCS-31 | Bridge port transmission selection | B-SR-A:M | N/A | N/A |
| PCS-32 | Bridge ATS selection on one class | B-SR-A:M | N/A | N/A |
| PCS-33 | Bridge CBS on the two highest classes | B-SR-A:M | N/A | N/A |
| PCS-34 | Ingress and egress VLAN ID translation | B-SR-A:M | N/A | N/A |

### Table A-4 · SR-B

| Item | Capability | Annex status | Client | Server |
| --- | --- | --- | --- | --- |
| PCS-35 | Acceptable frame types filter | B-SR-B:M / E-SR-B:M | N/A (X1) | Unverified |
| PCS-36 | SR-B maximum SDU size filtering | B-SR-B:M / E-SR-B:M | N/A (X1) | Partial |
| PCS-37 | SR-B flow metering | B-SR-B:M / E-SR-B:M | N/A (X1) | Partial |

### Table A-5 · SR-C

| Item | Capability | Annex status | Client | Server |
| --- | --- | --- | --- | --- |
| SR-C-SP | Bridge strict-priority algorithm | B-SR-C:M | N/A | N/A |
| SR-C-CBS | Bridge credit-based shaper | B-SR-C:M | N/A | N/A |
| SR-C-ATS | Bridge asynchronous traffic shaper | B-SR-C:M | N/A | N/A |

### Table A-6 · SR-D

| Item | Capability | Annex status | Client | Server |
| --- | --- | --- | --- | --- |
| SR-D-TimeSync | Activated port time synchronization | B-SR-D:M / E-SR-D:M | N/A | N/A |
| PCS-38 | Enhancements for scheduled traffic | B-SR-D:O / E-SR-D:M | N/A | N/A |
| PCS-39 | Ingress stream gates under SR-D | B-SR-D:O / E-SR-D:M | N/A | N/A |
| PCS-40 | Positive maximum stream gate control list length | B-SR-D:O / E-SR-D:M | N/A | N/A |

### Table A-7 · SR-E

| Item | Capability | Annex status | Client | Server |
| --- | --- | --- | --- | --- |
| SR-D-pMAC | Preemptable MAC | B-SR-E:M / E-SR-E:M | N/A | N/A |
| SR-D-eMAC | Express MAC | B-SR-E:M / E-SR-E:M | N/A | N/A |

## Applicability and exceptions

- **X1 · Client mandatory ingress.** TSN27 enables client stream identification for transmit. Client out-facing receive identification and per-stream ingress filtering are disabled in the configurations under declaration. This yields No for E-SR-B and PCS-9 through PCS-12. Its E-SR-B predicate leaves the client answers in Table A-4 inactive. This records the failure of the required parent item under §5.5.1(a). The same three SR-B requirements remain part of the profile the client would need to meet.
- **X2 · Server mandatory egress.** TSN27 runs the listener with the default single egress queue, without the configurable shapers used by the client. This yields No for PCS-13, PCS-14 and PCS-16 in the declared configuration. Evidence from the client cannot supply the listener's omitted capabilities.
- **SR-B.** The server's E-SR-B answer remains open, so Table A-4 shows what would be needed to resolve it. Section 5.7(c) and PCS-37 require flow metering for SR-B despite the standalone option in §5.5.3(f) and PCS-20. The same limited server meter observation informs both rows. Section 5.7(b) gives a lettered locator in IEEE 802.1DC-2024 §7.2.1.2. That subsection is unlettered in the inspected edition and explicitly points to the maximum-SDU provision in IEEE 802.1Q-2022 §8.6.5.3.1.
- **SR-D and SR-E.** Table A-6 assigns mandatory entries to the end station conditional on E-SR-D. Table A-7 assigns mandatory entries conditional on E-SR-E and prints the identifiers `SR-D-pMAC` and `SR-D-eMAC`. Sections 5.9 and 5.10 use permissive wording. The declaration retains the printed statuses and identifiers, with both predicates false for the supplied configurations. Table A-2's E-TimeSync predicate is SR-D-TimeSync. It is inactive here and no synchronization solution is declared. The [fixed-role clock observations](tsn-27.md#timing-and-limitations) ran in a separate backbone topology and supply no TSN27 endpoint answer.
- **Bridge exclusions.** All Table A-1 items are individually recorded in the CSV. Tables A-3 and A-5 appear because their bridge-only predicates keep them inactive for these endpoints. End-station queuing and shaping evidence belongs to Table A-2.

## Evidence behind the open rows

The server decodes 64 configured UDP destination-port values and assigns each to a separate stream path. The path checker varies the payload length across the 64 applications, then compares gate input, gate output and received length for each indexed path. This makes swaps detectable in the observed paths. It leaves out-facing placement and the header matching forms referenced by IEEE 802.1CB open. The size checker then crosses one 128-octet limit and observes the rejected unit at the stream gate with no corresponding delivery. This gives a size-boundary result for the selected path. [Path and meter checker](../../misc/automotive/check_stream_identity.py#L15-L45) · [Ingress size checker](../../misc/automotive/check_tsn27.py#L35-L55)

The three-frame meter check separates the size filter from the downstream colour decision by requiring all three frames to pass the size filter. At 10 Mbit/s it observes rejection of the middle frame, which arrives 50 µs after the first. At 25 Mbit/s the same frame passes. For acceptable frame types, the fixture would need distinguishable VLAN-tagged, priority-tagged and untagged traffic under the selected port admission policies and would need to observe whether each frame proceeds. [Meter evidence and its limits](tsn-27.md#ingress-and-egress)

On egress, the length sequences distinguish traffic mapped to all eight client queues, enough for the narrowly framed traffic-class count in PCS-16. The [simultaneous burst experiment](wired-28.md#which-class-transmits-first) checks the first three departures under two destination assignments, two credit samples and bounded ATS departure times. It leaves later arbitration decisions and complete shaper state transitions open. [Egress checker](../../misc/automotive/check_tsn27.py#L50-L71) · [Reviewed assertions](../../quality/claims.csv)
