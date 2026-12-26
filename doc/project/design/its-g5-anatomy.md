# How an ITS-G5 station sends a position report or a warning

A car announces its position to its neighbors. A roadside unit warns drivers
beyond its own radio range. Both use
[`ItsStation`](../../../src/rodas/node/its/ItsStation.ned), but the
destination determines what the next station does with the packet.

A Cooperative Awareness Message (CAM) carries information such as a vehicle's
position and motion to nearby stations. A Decentralized Environmental
Notification Message (DENM) describes an event for recipients in a geographic
area. Both use the Basic Transport Protocol (BTP) over GeoNetworking and
ITS-G5 radio access.

Use the [ITS-G5 user guide](../../src/users-guide/ch-its-g5.rst) for
configuration and the [developer
guide](../../src/developers-guide/ch-its-g5.rst) to follow a warning through
the code.

The model uses unsigned messages on one fixed 10 MHz channel per station. The simulation supplies the geographic coordinate system. For state ownership, timing and congestion feedback, see the [ITS-G5 model architecture](its-g5-model-architecture.md).

The radio descriptions below use the [extended INET framework](../../../README.md#extended-framework).
Stock INET 4.8.0 supports a limited profile 1 path. It lacks the profile 2
radio and the full airtime checks. The [compatibility guide](../../../COMPATIBILITY.md)
lists the differences from the original integrated INET branch.

## Station composition

```mermaid
flowchart TB
    subgraph station[ItsStation]
        direction TB
        source[DenmEventSource on roadside units] -.->|trigger event| denm[DenmService]
        cam[CamService] -.->|sample motion| position[ItsPosition]
        denm -.->|query time| position
        gn[GeoNetworking] -.->|sample and convert| position
        cam <-->|CAM| btp[Btp]
        denm <-->|DENM| btp
        btp <-->|BTP datagrams| gn
        gn <-->|GeoNetworking packets| wlan[ItsG5Interface]
    end
    wlan <-->|Wireless signals| medium[Scalar IEEE 802.11 radio medium]
```

Follow the solid arrows down from a **facilities service**, the part of
the station that interprets motion reports or warnings. They carry
packets or radio signals. Dotted arrows show local calls. For example,
the roadside event source asks `DenmService` to create a warning before
a packet exists.

The station's mobility module supplies the antenna's location and the position and velocity that `ItsPosition` converts into geographic coordinates, speed and heading. `ItsPosition` also supplies the common ITS time base. [Station composition](../../../src/rodas/node/its/ItsStation.ned), [position model](../../../src/rodas/networklayer/geonetworking/ItsPosition.cc)

| Part | Responsibility | Source |
| --- | --- | --- |
| `CamService`, `DenmService` | Generate and receive application messages. The codecs handle the modeled Release 2 containers as bytes using unaligned Packed Encoding Rules (UPER). | [CAM](../../../src/rodas/applications/its/CamService.cc), [DENM](../../../src/rodas/applications/its/DenmService.cc), [codecs](../../../src/rodas/applications/its/ItsFacilitiesCodec.h) |
| `Btp` | Adds a four-byte BTP-A or BTP-B header. On receive, the destination port selects the service. CAM and DENM use BTP-B on ports 2001 and 2002, respectively. | [Transport](../../../src/rodas/transportlayer/btp/Btp.cc), [headers](../../../src/rodas/transportlayer/btp/BtpHeader.msg) |
| `GeoNetworking` | Uses beacons and single-hop broadcasts to learn neighbors. Sends one-hop packets and forwards packets toward a circular destination area. Chooses the MAC destination at each hop. | [Router](../../../src/rodas/networklayer/geonetworking/GeoNetworking.cc), [forwarding](../../../src/rodas/networklayer/geonetworking/GeoNetworkingForwarding.cc) |
| `ItsG5Interface` | Composes the IEEE 802.11 encapsulation, MAC and radio for the selected access profile. Its optional Decentralized Congestion Control (DCC) policy can defer new data exchanges. | [Interface](../../../src/rodas/linklayer/ieee80211/ItsG5Interface.ned) |

## Access profiles

Two cars can communicate directly on the same channel without associating with an access point. IEEE 802.11 calls this operation outside the context of a basic service set (OCB). `Ieee80211MgmtOcb` sets the operating mode, and OCB data frames carry a wildcard BSSID. The MAC uses Enhanced Distributed Channel Access (EDCA), which gives traffic categories different contention settings. The interface disables Block Ack, aggregation and fragmentation. Unicast can still use an ordinary ACK and RTS/CTS protection. [Interface defaults](../../../src/rodas/linklayer/ieee80211/ItsG5Interface.ned), [OCB management](../../../src/rodas/linklayer/ieee80211/mgmt/Ieee80211MgmtOcb.cc), [OCB exchanges](../../../tests/protocol/wifi/itsg5/ocb-data-exchanges.md)

| Access profile | PHY mode set | Payload encapsulation |
| --- | --- | --- |
| **1** | `p`, legacy 10 MHz OFDM | `Ieee80211LlcLpd` adds LLC/SNAP. |
| **2** | `bd`, with native 10 MHz next-generation vehicular (NGV) and legacy 10 MHz OFDM modes | `ItsG5Llc` uses EtherType Protocol Discrimination (EPD) for native NGV and LLC/SNAP for backward-compatible `NON_NGV_10`. |

In the [mixed-profile
showcase](../../../showcases/wireless/itsg5/doc/profiles.rst), the profile 1
receiver accepted three CAMs and one DENM when the profile 2 sender used
`NON_NGV_10`. With native NGV it accepted no messages of either kind. Both
runs lasted four seconds on the same channel.

Setting `ItsStation.legacyGeoNetworking` enables that format for GeoNetworking on the profile 2 station, including on relay output. `ItsG5Llc` applies the fallback when the packet has no explicit `ItsG5TransmissionReq`. Otherwise, the request selects the format. With neither a request nor a matching legacy EtherType, the default is native NGV. A profile 2 receiver identifies the encapsulation from the PHY mode reported by the radio. [LLC selection](../../../src/rodas/linklayer/ieee80211/itsg5/ItsG5Llc.cc), [packet format request](../../../src/rodas/linklayer/ieee80211/itsg5/ItsG5TransmissionReq.msg)

The profile 2 rate selector chooses the legacy PHY mode for `NON_NGV_10`, including for an RTS protecting legacy data. For NGV, the rate selector combines the chosen modulation and coding scheme with the requested spacing of training symbols (midambles), and the radio uses that mode to build and check the PHY header. A request can add up to three copies of a `NON_NGV_10` group data frame. `ItsG5Tx` sends the copies a short interframe space apart, and a profile 2 receiver uses frame identity and timing to suppress duplicate delivery. [Rate selection](../../../src/rodas/linklayer/ieee80211/itsg5/ItsG5RateSelection.cc), [extended radio support](../../../COMPATIBILITY.md), [transmit repetitions](../../../src/rodas/linklayer/ieee80211/itsg5/ItsG5Tx.cc), [receive suppression](../../../src/rodas/linklayer/ieee80211/itsg5/ItsG5Mac.cc)

### Profile 2 access classes

Profile 2 specializes the shared IEEE 802.11 classes at four points. `ItsG5Llc` selects encapsulation and identifies the received format, `ItsG5RateSelection` selects the transmit mode, `ItsG5Tx` sends repetitions, and `ItsG5Mac` suppresses received repetitions. The hollow triangles point to C++ base classes or interfaces. The `tx` submodule relationship comes from NED. [Interface composition](../../../src/rodas/linklayer/ieee80211/ItsG5Interface.ned), [transmit submodule](../../../src/rodas/linklayer/ieee80211/itsg5/ItsG5Mac.ned), [receive selector contract](../../../src/rodas/linklayer/ieee80211/llc/IIeee80211LlcProtocolSelector.h)

```mermaid
classDiagram
    direction TB
    class IIeee80211LlcProtocolSelector {
        <<interface>>
        getProtocolForPacket(packet)
    }
    Ieee80211LlcLpd <|-- ItsG5Llc
    IIeee80211LlcProtocolSelector <|.. ItsG5Llc
    Ieee80211Mac ..> IIeee80211LlcProtocolSelector : queries on receive
    Ieee80211Mac <|-- ItsG5Mac
    ItsG5Mac *-- ItsG5Tx : tx submodule
    Tx <|-- ItsG5Tx
    QosRateSelection <|-- ItsG5RateSelection
```

## A car announces its position

`CamService` samples the car's motion, encodes the CAM and submits it to BTP. `GeoNetworking` sends it as a Single-Hop Broadcast (SHB). A receiving router learns the sender's position from the SHB, and BTP uses port 2001 to deliver the CAM to the receiving service. A newer position refreshes the neighbor record. On the sending side, the SHB announces the position itself, so the router reschedules its next beacon. [CAM service](../../../src/rodas/applications/its/CamService.cc), [SHB path](../../../src/rodas/networklayer/geonetworking/GeoNetworking.cc), [CAM checks](../../../tests/protocol/itsg5/cam-dissemination.md)

The profile 1 capture in the road showcase shows how the receiving stack finds each layer. The MAC starts with a broadcast destination. The LLC/SNAP EtherType names GeoNetworking, the GeoNetworking Common header names BTP-B, and the BTP-B destination port selects the CAM service. Native NGV puts the same GeoNetworking EtherType in its EPD header. The diagram shows the relevant fields in wire order and omits the MAC trailer. [Profile 1 capture](../../../showcases/wireless/itsg5/doc/profiles.rst), [GeoNetworking headers](../../../src/rodas/networklayer/geonetworking/GeoNetworkingBasicHeader.msg), [BTP headers](../../../src/rodas/transportlayer/btp/BtpHeader.msg)

```mermaid
flowchart LR
    mac[802.11 MAC header<br/>Broadcast destination] --> llc[LLC/SNAP header<br/>EtherType 0x8947]
    llc --> gn[GeoNetworking headers<br/>SHB, next header 2]
    gn --> btp[BTP-B header<br/>Port 2001]
    btp --> cam[CAM bytes]
```

## A warning reaches a circle beyond the roadside unit

In the end-to-end station fixture, four stations sit at 0, 60, 120 and 180 m along a road. The roadside unit at 0 m submits a DENM to BTP port 2002 and requests a GeoBroadcast (GBC) to a circle centered at 150 m with a radius of 37 m. The relay at 60 m is outside the circle. The vehicle at 120 m and the final receiver at 180 m are inside. [End-to-end station fixture](../../../tests/protocol/itsg5/ItsG5EndToEnd.test), [scenario and checks](../../../tests/protocol/itsg5/end-to-end-stations.md)

```mermaid
flowchart TB
    source[Roadside unit at 0 m] -->|Unicast| relay[Relay at 60 m]
    subgraph area[" "]
        direction TB
        first[Vehicle at 120 m<br/>Inside the circle] -->|Broadcast| second[Receiver at 180 m<br/>Inside the circle]
        first -->|Local delivery| denm[Vehicle's DenmService]
    end
    relay -->|Unicast| first
```

Outside the circle, the router chooses a known neighbor that is closer to its center. Inside the circle, a router can both deliver to its own BTP module and broadcast to reach other stations in the area. A packet with one hop remaining is eligible for local delivery only. Each relay sets the link destination for its next hop and preserves the original GeoNetworking source and GBC sequence number so receivers can identify duplicates across hops. [Forwarding implementation](../../../src/rodas/networklayer/geonetworking/GeoNetworkingForwarding.cc), [GBC checks](../../../tests/protocol/itsg5/geonetworking-gbc.md)

Suppose the relay at 60 m receives the warning before learning of a suitable next hop. The packet's store-carry-forward flag tells it to buffer the packet when set and to fall back to broadcast when clear. The router rechecks buffered packets when a beacon or SHB arrives. It forwards with a reduced lifetime if a neighbor becomes available in time, or drops the packet when its lifetime runs out. [Forwarding and lifetime handling](../../../src/rodas/networklayer/geonetworking/GeoNetworkingForwarding.cc), [buffering checks](../../../tests/protocol/itsg5/geonetworking-gbc.md)

## Where to observe the path

In the [`DenmLayers` run](../../../examples/automotive/visualization.md),
the relay forwarded the first packet after 0.248 ms without accepting the
warning locally. The two in-area services accepted it at 0.663 and
1.079 ms after submission. A forwarding event and a service acceptance
answer different questions.

`camGenerated` and `denmSubmitted` mark submissions at the facilities layer. `camTransmitted` marks the first radio transmission start for a particular CAM, and `camReceived` and `denmReceived` mark messages that the receiving service accepts. A station's optional capture records outgoing IEEE 802.11 MAC frames on transmission completion. The GeoNetworking and BTP dissectors can follow the headers to the facilities payload bytes. [Station composition](../../../src/rodas/node/its/ItsStation.ned), [GeoNetworking dissector](../../../src/rodas/networklayer/geonetworking/GeoNetworkingProtocolDissector.cc), [BTP dissector](../../../src/rodas/transportlayer/btp/BtpProtocolDissector.cc), [showcases](../../../showcases/wireless/itsg5/doc/index.rst)

The end-to-end station checks exercise both access profiles and the mixed legacy format over INET's simulated radio. A separate interoperability test uses Vanetza as a peer at the GeoNetworking boundary. For example, it feeds a Vanetza-produced CAM into the RODAS router and checks that the CAM service receives it on BTP-B port 2001 with the expected station ID and position. The regular protocol suite replays the checked-in bytes. The external test also sends RODAS's output bytes back to Vanetza. [End-to-end station checks](../../../tests/protocol/itsg5/end-to-end-stations.md), [Vanetza test architecture](its-g5-model-architecture.md#vanetza-interoperability)
