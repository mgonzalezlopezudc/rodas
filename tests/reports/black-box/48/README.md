# Review 48 · Deriving checks from the standards

Start with the [SOME/IP-TP statement catalog](../../../../doc/project/evidence/standard/autosar/someip-r22-11/catalog.md).
The [feature map](../../../../doc/project/evidence/protocol/someip-tp/features.md)
covers the complete set of 35 identifiers and 36 role rows. Its
[seven check designs](../../../../doc/project/evidence/protocol/someip-tp/checks.md)
specify inputs and discriminating outputs independently of the model.
The [implementation inventory](../46/features.csv) and [claim register](../../../quality/claims.csv)
then show which observations exist. A check design can contain unexecuted
cases. The [live register](../../conformance/someip.csv) governs verdicts.

For the other targets the following designs identify a bounded first
check and a reason a plausible implementation might fail. They extend
the [FlexRay catalog and check workflow](../../../../doc/project/evidence/protocol/flexray/standards.md).
They leave full statement enumeration outside SOME/IP-TP open.

| Source and role | Feature | Independent discriminator |
| --- | --- | --- |
| ISO 11898-1:2024 §§6.6.10, 6.6.11 and 7.3.2, receivers | F034, F038 | Hold the transmitted bit sequence fixed. Move one receiver clock at a time. Compare each sample with an independently timed wire, check ACK contributions separately and repeat with a tolerable shift. Reject a model that fails every unequal clock. |
| AUTOSAR CP R24-11 SWS_CanTp_00283, grant sender | F028, F094 | Choose three different octets for incoming target, outgoing target and address extension. Decode byte zero of each grant independently. Extended addressing requires the outgoing target for the selected branch. Mixed addressing requires the extension. A copied inbound target fails. |
| ISO 15765-2:2024 §§9.7–9.8, both endpoints | F025 | Count WAIT messages sent by the grant producer separately from those seen by the data sender. Repeat at and above each configured limit and after a new block. Defer the normative allocation and outcome until the complete edition is available. |
| FlexRay Protocol 3.0.1 §§8.5–8.7, integrating and active controllers | F069–F071 | Use an external timebase for cycle starts and transmissions. Reverse opposed drift, suppress one channel, restore it and compare accepted pairs and correction with a separate microtick calculation. Count the two copies of one identity only once. |
| IEEE 802.1DG-2025 §§5.3–5.5, ports | F079–F085 | Launch opposite traffic with overlapping serialization intervals. Independently record both receivers and compare with staggered launches. Check ingress policy by changing only the tag on otherwise identical traffic. |
| IEEE 802.1CB-2017 §§7.4.3 and 10.4.1.6, recovery | F093 | Hold payload constant while changing sequence and then hold sequence constant while changing payload. Sweep delay relative to retained history. Count the output per input sequence through wrap and reset. |
| TS 38.214 V16.11.0 §8.1.4 and TS 38.212 V16.14.0 §8.3.1.1, selector and encoder | F179, F226 | Enumerate allowed slot and subchannel pairs before applying a known sensing report. Compare the entire returned set. Independently read the three priority bits, checking 000 for priority 1 and 111 for 8. Alter only resource assignments and verify that decoding moves the intended grant. |
