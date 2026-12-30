# What passes through the bridge

The [bridge checker](../../../examples/automotive/tsn30/check_bridge30.py) separates three questions behind the IEEE 802.1DG-2025 bridge assessment in §§5.4.1, 5.6 and 5.7. Each needs its own observation point. Counting packets at a destination alone would miss a wrong internal gate, an altered priority tag or a multicast copy on the wrong port.

## Stream paths

The [configuration generator](../../../examples/automotive/tsn30/scale.py) assigns each stream a destination UDP port and a distinct payload size. For stream 191 the sender uses port 1191 and a 228-byte payload. The ingress and egress vectors of bridge gate 191 must each record a single 2,048-bit packet, including the 28 IPv4 and UDP header bytes. Sink 191 must see the original 228 bytes by length. A swapped gate or duplicate packet therefore fails even if the total delivered count stays constant.

This comparison passed for every index in the five-port bridge with 192 streams and the ten-port bridge with 256 streams. Sends are staggered by 100 µs on one client-to-server path. The result leaves simultaneous all-port load, arbitrary identification masks and combined policing limits open.

## Serialized tags

A separate run reads the client and server captures. Both contain the VLAN protocol identifier 0x8100 followed by tag control information 0xc00a for UDP port 1000 and 0xe00a for port 2000. Both carry VID 10, with priority code points 6 and 7 respectively. The captured lengths are 150 and 160 bytes. This establishes the two serialized cases independently of the gate vectors.

## Multicast membership

Three datagrams for 239.1.2.3 enter the bridge in successive millisecond intervals. Before registration both outputs see the first frame. At 1.5 ms the [registration module](../../../src/rodas/applications/automotive/policing/MulticastRegistration.cc) adds one forwarding-table member and only that output sees the second frame. After a second registration at 2.5 ms both outputs see the third. Reversing the port assignments reverses the second frame's destination. The checker compares complete copies with the ingress frames and checks the address mapping to 01:00:5e:01:02:03. Membership is installed locally. Protocol exchanges, withdrawal and expiry remain open.

Run `python3 examples/automotive/tsn30/check_bridge30.py` with the release environment loaded.
