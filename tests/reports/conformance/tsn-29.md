# Bidirectional stations, VLAN admission and bridge filtering

The [TSN29 fixture](../../../examples/automotive/tsn29/omnetpp.ini) sends simultaneous 100- and 110-byte UDP payloads in opposite directions through a two-port bridge. Each endpoint identifies its outgoing stream, has eight egress queues and decodes and filters the incoming stream. This closes the one-way configuration gap in [the review 28 end-station assessment](pcs-28.md), but does not establish a complete profile conformance statement: each endpoint exercises only one ingress path, and the UDP-port decoder does not establish the out-facing identification forms specified by IEEE 802.1CB.

## Admission and identification

The bridge's VLAN policy is configured independently for ingress and egress. The [checker](../../misc/automotive/check_tsn29.py) configures each sender in three ways, untagged, priority tagged with VLAN ID 0, and VLAN-tagged with ID 10. For each type it runs a matching ingress acceptance list and a list accepting only ID 11. Both distinct lengths enter the bridge ingress filter in every run. In the matching runs both pass the filter, pass their respective endpoint stream gates and reach the intended UDP sinks. In the ID 11 runs both are dropped at bridge ingress, and neither reaches an endpoint gate or sink. The checker observes modeled VLAN-ID acceptance. It does not inspect serialized tags, select the standard Acceptable Frame Types setting or establish endpoint port admission.

A separate run deliberately changes the client's incoming UDP-port decoder match. Its stream gate then sees nothing, although the 110-byte payload is delivered because the configured classifier's default path bypasses the gate. The reverse direction still reaches its sink. Thus delivery alone cannot establish that the intended stream was identified or policed. The normal matching runs compare each gate's input and output as well as sink payload length; they do not establish the complete identification mask or passive-function placement required by IEEE 802.1DG §5.5.1 and Annex D.11.

## Bridge paths and size boundary

The [bridge configuration](../../../examples/automotive/tsn29/bridge.ini) extends TSN27 with 64 independently decoded ingress streams and per-stream gates on the switch. Payloads range from 37 through 100 bytes, making the corresponding IP packet lengths distinct. The checker requires each indexed gate to receive and forward its own length and the corresponding sink to receive it. A second run increases the last payload to 101 bytes. Its 129-byte gate input exceeds the configured 128-byte maximum SDU, is dropped at that gate and does not reach its sink; the other 63 still pass. A further configuration expands the bridge and receiver to 128 paths, raises their size and meter-burst limits to 256 bytes, and sends payloads from 37 through 164 bytes. The checker requires each switch gate to receive and forward its distinct length and the corresponding sink to receive it. This establishes 128 configured paths in the two-port model, not an upper resource limit or the requirement for bridges with three or more ports and all combinations of filters and identification masks.

IEEE 802.1DG §5.6(e) specifies 128 identification functions below five ports, 192 for five through nine ports and 256 above nine. The two-port case exercises the first numerical target with distinct lengths. A length at a gate does not demonstrate support for every required selector or mask.

## Multicast table capacity

The [native fixture](../../module/TsnRegistration29.test) exercises a separate resource. It inserts 1,024 group addresses on VLAN 10 with alternating singleton port maps. The first group initially has no entry on VLAN 11. Adding it there on the opposite port leaves all 1,024 original lookups correct. This directly tests the table interface used by the switch.

IEEE 802.1DG §5.4.1(j) calls for at least 1,024 MAC Address Registration Entries. IEEE 802.1Q-2022 §8.8.4 also describes how registration protocols maintain those entries. Direct insertion bypasses those protocols. Groups assigned the same port could alias without changing these observations, and no data frame traverses the table in this fixture.

## Arbitration beyond the first handoff

A second use of [TSN27](../../../examples/automotive/tsn27/omnetpp.ini) starts four packets per class at 5 µs intervals in queues 1, 6 and 7. Queues 6 and 7 use 10 Mbit/s credit-based shapers; queue 1 is unshaped. The first transmissions start at 1 ms (class 7), 1.01176 ms (class 6), and 1.02344 ms (class 1). At that third handoff the latest recorded credits for both CBS classes are negative while those queues still contain packets. All four class-1 packets depart before the second departures of classes 6 and 7. The test stops at 1.2 ms with two packets still queued in each CBS class. This demonstrates additional decisions under this particular backlog and credit history; it does not prove every arbitration, credit transition, or shaper configuration.

Run the checker from the repository root with the release environment loaded:

```bash
python3 tests/misc/automotive/check_tsn29.py
```

The observations are simulation results for these configurations, rather than a physical Ethernet or complete IEEE conformance test. The applicable profile is [IEEE 802.1DG-2025](https://standards.ieee.org/ieee/802.1DG/7480/); in particular, its bridge identification resource requirement depends on port count and cannot be inferred solely from this two-port scenario.
