# Coupled LIN, CAN and UDP experiment

Run `python3 examples/automotive/recovery/check.py` after activating `setenv`
and building release. The numbered LIN response initiates separate CAN and UDP
state machines. The UDP gateway sends a two-byte management datagram and a
request to a remote IP host over Ethernet. The peer sends a matching response.
The gateway periodically sends management datagrams until its hold expires,
and the peer goes inactive after a receive timeout. `NoDoor` suppresses the
LIN publisher and neither cluster starts the service.

The configured run receives the UDP response 18.34 µs after the request and
CAN confirmation 3.492 ms after the LIN response. UDP logical participation
ends at 50.583333333 ms at the gateway and 60.589143333 ms at the peer. These
are independent timers and real UDP packets on an Ethernet connection. The
payloads and timer transitions are scenario choices. The two-byte demo omits the standard
AUTOSAR UdpNm fields and callbacks. No UDP diagnostic service traverses CAN. Physical wake filtering,
ECU power, transceiver readiness, and dynamic address/transport recovery are
not modeled. See the [CanNm experiment](../management/README.md) for the CAN
state and power limitations.

## Optional UdpNm channel

`UdpRepeat` uses the same LIN trigger to start an eight-byte unicast NM
exchange. The gateway requests a new repeat phase at 42 ms. In `UdpCluster`
the peer ignores that request because it belongs to a different cluster.
The [profile comparison](../../../tests/reports/conformance/autosar.md)
describes the timers and capture checks for this channel and its CAN counterpart.

`UdpMulticast` sends the eight-byte NM profile to 224.0.0.100 on the Ethernet link, with both endpoints joining that group. The peer's Ethernet capture records the destination and payload; the management example's `check_autosar_next.py` checks the capture and the peer's transition to Repeat Message State. This scenario uses a single link and interface.
