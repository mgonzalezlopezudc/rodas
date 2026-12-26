# ITS-G5 model architecture

A car records its position at 1.000 s. Its radio starts sending the report at
1.025 s. The position in this Cooperative Awareness Message (CAM) is already
25 ms old when transmission begins.

To account for that time, start at the **facilities service**, which decides
when to generate the report. The GeoNetworking router chooses the destination.
The medium access control (MAC) layer decides when transmission can start. A
Decentralized Environmental Notification Message (DENM) follows the same path
but identifies an event that can outlive several packets.

Start with [station composition](its-g5-anatomy.md), the [user guide](../../src/users-guide/ch-its-g5.rst)
or the [developer walkthrough](../../src/developers-guide/ch-its-g5.rst).
The radio and admission details below describe RODAS with the
[extended framework](../../../README.md#extended-framework).
The original integrated project kept the shared Wi-Fi code in the same
source tree. Standalone RODAS now uses the selected INET dependency for
that code. See [compatibility](../../../COMPATIBILITY.md) before comparing
with stock INET 4.8.0 runs.

## State and its owners

| State | Owner and lifetime |
| --- | --- |
| Access configuration and PHY state | The `ItsG5Interface` NED composition selects the profile. The mode catalog supplies immutable PHY definitions, and the radio owns its current channel and activity. |
| Position and ITS time | Mobility supplies scene position and velocity. `ItsPosition` converts these on demand and adds the configured ITS epoch offset to simulation time in milliseconds. |
| Learned locations and forwarding | `GeoNetworking` owns expiring location and neighbor records, packet-rate estimates and recent GeoBroadcast sequence numbers per originator. A direct announcement refreshes neighbor presence, and a newer position vector refreshes the location. The router owns buffered packets until it forwards, expires or evicts them. |
| Transport endpoints | `Btp` owns the port-to-gate mapping and the active socket IDs. Each facilities service owns its `BtpSocket` and receive callback. |
| CAM generation | `CamService` owns the generation timer and the record of motion encoded in the last CAM to start transmission. |
| Rider and pedestrian reports | [VamService](its-g5-vam.md) sends periodic VRU Awareness Messages and passes decoded reports to local listeners. |
| DENM actions | `DenmService` owns originated and received actions and tracks repetitions, updates, cancellations and expiry. |
| Congestion and channel access | The measurement module owns channel observations. `GeoNetworking` owns peer reports and the global busy-ratio calculation. `ItsG5Dcc` owns airtime accounting and admission. `Hcf` and the EDCA functions own deferred frames, queues and contention. |

### One warning can travel in several packets

The router looks up neighbors by the MAC portion of their GeoNetworking address. The facilities service uses the station ID carried in a CAM or DENM. A DENM action ID pairs that station ID with an action sequence number. For example, two submissions that repeat the same roadside warning carry the same DENM action ID but receive distinct GeoBroadcast sequence numbers. The router can recognize a duplicate of either packet, and the destination service can recognize both packets as the same warning. [Station identity](../../../src/rodas/node/its/ItsStation.ned), [GeoNetworking address and headers](../../../src/rodas/networklayer/geonetworking/GeoNetworking.cc), [DENM action handling](../../../src/rodas/applications/its/DenmService.cc)

## Packet and service boundaries

A sender uses **tags** to pass instructions between its own modules.
The receiver gets the fields encoded in the transmitted headers and
builds its own local tags. Trace the following steps for a packet with
traffic class 2.

1. The facilities service requests a port from the Basic Transport
   Protocol (BTP) and selects a GeoNetworking delivery type.
2. BTP writes the port into its header and tells GeoNetworking which
   next-header value identifies that BTP format.
3. The router writes traffic class 2 into the GeoNetworking Common
   header. It gives the local MAC a destination in `MacAddressReq` and
   user priority 3 in `UserPriorityReq`.
4. Each relay reads the same traffic class and makes its own mapping
   to MAC priority for the next hop.

[BTP tags](../../../src/rodas/transportlayer/contract/btp/BtpPortTag.msg), [GeoNetworking tags](../../../src/rodas/networklayer/geonetworking/GeoNetworkingReq.msg), [traffic-class mapping](../../../src/rodas/networklayer/geonetworking/GeoNetworking.cc), [queue and frame checks](../../../tests/protocol/itsg5/end-to-end-stations.md)

Facilities services use `BtpSocket` to bind a port by direct call to the BTP module at the far end of their output gate. Datagrams travel over the gates. On receive, BTP selects the gate by destination port and attaches the socket ID. The socket calls the service only for a matching indication on an open socket. Rebinding assigns a new ID, so a queued indication for the old binding cannot reach the new callback. [BTP socket](../../../src/rodas/transportlayer/contract/btp/BtpSocket.cc), [transport module](../../../src/rodas/transportlayer/btp/Btp.cc)

Position and time use direct queries. `GeoNetworking` samples `ItsPosition` to build a source position vector or to decide whether it can advance a packet toward its destination. The facilities services use the same time base to stamp messages and interpret expiry. The roadside event source calls `DenmService::trigger` with the event and destination area. `DenmService` also exposes update and cancellation calls. [Position queries](../../../src/rodas/networklayer/geonetworking/ItsPosition.cc), [event source](../../../src/rodas/applications/its/DenmEventSource.cc), [DENM service](../../../src/rodas/applications/its/DenmService.cc)

### Facilities and BTP classes

Each filled diamond marks a socket member owned by a facilities service. The callback interface delivers a received packet to that service, and `IBtpSocketService` provides the operations for binding and closing its port. [Socket declaration](../../../src/rodas/transportlayer/contract/btp/BtpSocket.h), [binding interface](../../../src/rodas/transportlayer/contract/btp/IBtpSocketService.h), [CAM service](../../../src/rodas/applications/its/CamService.h), [DENM service](../../../src/rodas/applications/its/DenmService.h)

```mermaid
classDiagram
    direction TB
    class SocketCallback["BtpSocket::ICallback"] {
        <<interface>>
        socketDataArrived(socket, packet, indication)
    }
    class IBtpSocketService {
        <<interface>>
        bindSocket(inputGate, port, socketId)
        closeSocket(inputGate, socketId)
    }
    CamService *-- BtpSocket : socket
    DenmService *-- BtpSocket : socket
    SocketCallback <|.. CamService
    SocketCallback <|.. DenmService
    BtpSocket --> SocketCallback : calls on delivery
    BtpSocket ..> IBtpSocketService : binds and closes
    IBtpSocketService <|.. Btp
```

### Position and coordinate classes

`ItsPosition` queries mobility through `IMobility` and converts through `IGeographicCoordinateSystem`. For example, `GeoNetworking` uses `sample()` when writing the source position and `toScene()` when comparing distances to a destination area. [Position contract](../../../src/rodas/networklayer/geonetworking/ItsPosition.h), [source position](../../../src/rodas/networklayer/geonetworking/GeoNetworking.cc), [forwarding decisions](../../../src/rodas/networklayer/geonetworking/GeoNetworkingForwarding.cc)

```mermaid
classDiagram
    direction TB
    class ItsPosition {
        sample() ItsPositionSample
        getTimestamp()
        toSimulationTime(timestamp)
        toScene(position)
    }
    class IMobility {
        <<interface>>
    }
    class IGeographicCoordinateSystem {
        <<interface>>
    }
    GeoNetworking --> ItsPosition : queries position
    ItsPosition --> IMobility : reads position and velocity
    ItsPosition --> IGeographicCoordinateSystem : converts coordinates
```

## Congestion measurement and admission

Channel busy ratio describes how much of a measurement window the channel was occupied. Airtime accounting measures how long this station itself transmitted. Decentralized congestion control (DCC) uses both to determine when the
station can start another data exchange. The MAC's hybrid coordination
function (`Hcf`) manages contention through Enhanced Distributed Channel
Access (EDCA). Winning access is only one condition for transmission.
The exchange must also fit within the DCC limits.

```mermaid
flowchart TB
    medium[Radio medium] -->|Signal arrivals for profile 1| meter[Profile-specific measurement]
    radio[Radio] -->|Radio state| meter
    meter -->|Local busy ratio| gn[GeoNetworking]
    neighbors[Neighbor routers] <-->|SHB congestion reports| gn
    meter -->|Local busy ratio| dcc[ItsG5Dcc]
    gn -->|Global busy ratio when configured| dcc
    radio -->|Completed transmissions| dcc
    dcc -.->|Admission changed signal| hcf[Hcf]
    hcf -->|Can this exchange start now?| dcc
```

Both profiles report `localChannelBusyRatio` over 100 ms windows.
When the radio sleeps or is off, the observation is unavailable. The
profiles differ in what counts as occupied time.

- **Profile 1.** `ItsG5LocalBusyRatio` measures intervals covered by
  same-channel 10 MHz IEEE 802.11 signals above −85 dBm. Overlaps count
  once. Disable arrival filters in the scalar medium so the observer
  also sees these signals during a local transmission.
- **Profile 2.** `ItsG5RadioEnvironmentMeasurement` counts time when the
  radio is transmitting, receiving or reporting a busy channel. It
  reports occupancy in whole percentages.

[Profile 1 observer](../../../src/rodas/linklayer/ieee80211/itsg5/ItsG5LocalBusyRatio.cc), [profile 2 observer](../../../src/rodas/linklayer/ieee80211/itsg5/ItsG5RadioEnvironmentMeasurement.cc)

With network congestion reporting enabled, the router puts its local busy ratio, its estimate for one-hop neighbors and transmit power into outgoing single-hop broadcasts (SHBs). It stores incoming reports from direct SHBs that refresh the source position, and each report has its own expiry. Once a previous local sample is available, the router periodically publishes the maximum of that sample and the one- and two-hop estimates as `globalChannelBusyRatio`. `ItsG5Dcc` uses the global value when finite and otherwise uses the local measurement. [SHB receive path](../../../src/rodas/networklayer/geonetworking/GeoNetworking.cc), [congestion reporting](../../../src/rodas/networklayer/geonetworking/GeoNetworkingCongestion.cc), [DCC policy](../../../src/rodas/linklayer/ieee80211/itsg5/ItsG5Dcc.cc)

`ItsStation.globalCongestionEnabled` configures the reporting path. `wlan.dccEnabled` controls whether the MAC uses the access policy. Both default to enabled. The local measurement module is present in either access profile. [Station wiring](../../../src/rodas/node/its/ItsStation.ned), [interface configuration](../../../src/rodas/linklayer/ieee80211/ItsG5Interface.ned)

### Can the exchange fit within the airtime budget?

In the extended build, when `Hcf` prepares a new data exchange, it passes the planned local transmissions to `IDataTransmissionAdmission`. The plan includes every data copy and any local request-to-send (RTS) frame. Peer responses and interframe spaces determine the gaps between those transmissions. `ItsG5Dcc` checks the 4 ms limit for data airtime, the 30 ms airtime budget in a rolling one-second window, and the required off-time after data. `Hcf` drops a frame if its exchange can never meet the limits. When it can fit later, `Hcf` retains the frame and uses its timer and admission-change notifications to decide when to contend again. [Admission contract](../../../src/rodas/linklayer/ieee80211/mac/contract/IDataTransmissionAdmission.h), [DCC policy](../../../src/rodas/linklayer/ieee80211/itsg5/ItsG5Dcc.cc), [DCC limits](../../../src/rodas/linklayer/ieee80211/itsg5/ItsG5Dcc.h)

`DataTransmissionExchange` is the proposal `Hcf` builds for the policy. Its interval offsets run from the first proposed PHY transmission. The admission policy uses those offsets to determine which transmissions would occupy airtime in the current window. [Exchange and policy declarations](../../../src/rodas/linklayer/ieee80211/mac/contract/IDataTransmissionAdmission.h), [ITS-G5 policy declaration](../../../src/rodas/linklayer/ieee80211/itsg5/ItsG5Dcc.h)

```mermaid
classDiagram
    direction LR
    class IDataTransmissionAdmission {
        <<interface>>
        isAvailable()
        canEverAdmit(exchange)
        getEarliestStart(exchange, now)
    }
    class DataTransmissionExchange {
        intervals
        dataAirtime
    }
    Hcf --> IDataTransmissionAdmission : queries
    Hcf ..> DataTransmissionExchange : builds
    IDataTransmissionAdmission ..> DataTransmissionExchange : takes as input
    IDataTransmissionAdmission <|.. ItsG5Dcc
```

**Example with a deferred data frame.** Suppose a station finishes transmitting data at 200 ms, the busy ratio stays below 62%, and there is room in its rolling budget. The policy's 25 ms minimum off-time makes the next exchange eligible at 225 ms. An EDCA grant at 210 ms is too early, so `Hcf` defers the frame and must gain channel access again before sending. If the station owes an ACK during that wait, it sends the ACK at the response time. The radio reports its completed airtime to `ItsG5Dcc`, which charges it to the rolling budget. [Local airtime checks](../../../tests/protocol/wifi/itsg5/local-dcc-airtime.md), [HCF admission checks](../../../tests/protocol/wifi/itsg5/hcf-data-admission.md)

**Stock INET 4.8.0.** The RODAS [`ItsG5Hcf` adapter](../../../src/rodas/linklayer/ieee80211/itsg5/ItsG5Hcf.ned)
checks the required quiet interval before contention and again on a
grant. It cannot reserve the full proposed exchange or enforce the
4 ms and 30 ms limits above. Use the extended build for airtime studies.

## Facilities timing and feedback

**CAM generation and transmission.** Suppose a vehicle samples its motion and submits a CAM at 1.000 s, and the radio starts the transmission at 1.025 s. The next generation interval starts at 1.000 s. Only at 1.025 s does the service use the transmitted position, speed and heading as the reference for the next motion check. The value comes from the earlier sample, even if the car has moved during the wait. `CamTransmissionTag` carries those values to the local radio notification, and repeated copies share a packet tree ID so the service counts the transmission start once. [CAM scheduling and feedback](../../../src/rodas/applications/its/CamService.cc), [CAM transmission tag](../../../src/rodas/applications/its/CamTransmissionTag.msg)

```mermaid
sequenceDiagram
    participant CAM as CamService
    participant Stack as BTP and GeoNetworking
    participant MAC as IEEE 802.11 MAC
    participant PHY as Radio
    Note over CAM: 1.000 s, sample motion and record generation
    CAM->>Stack: Submit CAM with motion tag
    Stack->>MAC: Submit single-hop broadcast
    Note over MAC: Wait for admission and channel access
    MAC->>PHY: Send frame
    PHY-->>CAM: 1.025 s, transmissionStarted for that CAM
    Note over CAM: Record transmitted motion for future checks
```

Vehicle CAM generation uses periodic motion checks and an interval deadline that can fall between checks. A motion trigger must satisfy the configured CAM minimum interval. The roadside service follows its configured periodic interval. The access policy applies to the submitted frame when the MAC tries to send it. [CAM scheduling](../../../src/rodas/applications/its/CamService.cc), [admission interface](../../../src/rodas/linklayer/ieee80211/mac/contract/IDataTransmissionAdmission.h)

### How long does a warning remain valid?

In [`DenmLayers`](../../../examples/automotive/visualization.md), the first
warning at 0.75 s expires at 2.75 s. A repeat at 1.00 s has only 1.75 s
left. Resending the packet does not restart the action's lifetime.

1. **Sender.** `DenmService` repeats submissions only within the configured
   repetition window and the action's validity period. Each packet starts
   with the remaining lifetime.
2. **Router and MAC.** GeoNetworking encodes the lifetime and reduces it
   after buffering. The remaining time also limits how long the frame
   can wait for channel access.
3. **Receiver.** The service calculates expiry from the detection time
   and validity. It discards expired messages, checks detection and
   reference times on updates, and keeps accepted cancellations until
   expiry. A delayed copy cannot reopen a cancelled action during that
   period.

[DENM timing](../../../src/rodas/applications/its/DenmService.cc), [GeoNetworking lifetime handling](../../../src/rodas/networklayer/geonetworking/GeoNetworkingForwarding.cc), [extended framework deadline support](../../../COMPATIBILITY.md)

## Initialization and lifetime boundaries

- **During initialization**, the interface validates the profile and channel, and BTP validates a distinct port for each pair of service gates. The router installs its EtherType mapping at the local stage and reads the assigned MAC address at the network-layer stage. The services bind their sockets at the final stage, when the observers also begin their measurement if the radio is active. With DCC enabled, independently initiated data waits until the policy has a finite busy-ratio sample. [Interface initialization](../../../src/rodas/linklayer/ieee80211/ItsG5Interface.cc), [BTP](../../../src/rodas/transportlayer/btp/Btp.cc), [router](../../../src/rodas/networklayer/geonetworking/GeoNetworking.cc), [admission readiness](../../../src/rodas/linklayer/ieee80211/itsg5/ItsG5Dcc.h)
- **During operation**, the router handles `beaconEnabled` and `congestionEnabled` by updating its timers. Disabling congestion reporting also clears stored reports. The observers follow the radio mode, and the profile 2 MAC clears its short-lived receive repetition records on channel change, stop and crash. Facilities and router timers and state are cleaned up on destruction. [Router parameters](../../../src/rodas/networklayer/geonetworking/GeoNetworking.ned), [congestion transitions](../../../src/rodas/networklayer/geonetworking/GeoNetworkingCongestion.cc), [MAC repetition lifetime](../../../src/rodas/linklayer/ieee80211/itsg5/ItsG5Mac.cc)

## Vanetza interoperability

`ItsStation` runs RODAS GeoNetworking, BTP, facilities codecs and congestion control over INET's IEEE 802.11 models. Vanetza serves as an independent test peer. The dedicated `run_interop.py` driver checks the pinned Vanetza revision, builds a standalone `inet_interop_peer` executable and exchanges binary files with the RODAS protocol test. The regular protocol suite reads the checked-in Vanetza fixtures directly. [Station composition](../../../src/rodas/node/its/ItsStation.ned), [external driver](../../../tests/protocol/itsg5/vanetza/run_interop.py), [checked-in fixtures](../../../tests/protocol/itsg5/vanetza/fixtures/), [build and run instructions](../../../tests/protocol/itsg5/vanetza-interoperability.md)

The test connects `VanetzaBoundary` to `GeoNetworking.lowerLayerIn` and `lowerLayerOut`. This is where the station normally connects its access interface. The exchanged bytes start with the GeoNetworking Basic header and include the BTP header and payload. The test adapters supply link addresses separately. The test's `ItsG5Interface` supplies the configured station MAC address and transmit power. [RODAS test wiring and adapter](../../../tests/protocol/itsg5/VanetzaInteroperability.test), [Vanetza peer](../../../tests/protocol/itsg5/vanetza/interop_peer.cpp)

```mermaid
sequenceDiagram
    participant V as Vanetza peer
    participant F as Binary files
    participant B as VanetzaBoundary
    participant G as RODAS GeoNetworking
    V->>F: Write peer packets
    F-->>B: Read fixture bytes
    B->>G: Inject bytes with link addresses
    Note over G: BTP delivers to the receiving endpoint
    G->>B: Output newly originated packets
    B->>F: Write RODAS packets
    F-->>V: Read RODAS output
    Note over V: Check delivery and decoded fields
```

The exchange checks a BTP-A single-hop broadcast, a BTP-B CAM on port 2001 and a BTP-B DENM on port 2002 addressed to a circle. It checks endpoint delivery and fields such as the CAM station ID and position, the DENM action ID and circle radius, and the congestion word carried by a single-hop broadcast. These cases use shared unsigned GeoNetworking version 1 formats. RODAS's separate protocol fixtures exercise the relay rules, congestion calculation and radio behavior. [Interoperability cases](../../../tests/protocol/itsg5/vanetza-interoperability.md), [GeoBroadcast checks](../../../tests/protocol/itsg5/geonetworking-gbc.md), [network congestion checks](../../../tests/protocol/itsg5/geonetworking-dcc-net.md), [on-air station checks](../../../tests/protocol/itsg5/end-to-end-stations.md)

Vanetza also checks the facilities encoding. The reference-vector script uses `asn1tools` with pinned ETSI ASN.1 schemas supplied separately to encode CAM and DENM messages. The peer decodes and re-encodes those bytes and supplies a vehicle CAM extension vector for RODAS to round-trip. RODAS's own UPER codec uses integer constraints generated directly from the pinned ETSI schemas by a script in the same test directory. [Reference vectors](../../../tests/protocol/itsg5/vanetza/reference_vectors.py), [Vanetza peer](../../../tests/protocol/itsg5/vanetza/interop_peer.cpp), [constraint generator](../../../tests/protocol/itsg5/vanetza/generate_facilities_constraints.py), [codec experiment](../../../tests/protocol/itsg5/vanetza/codec-experiment.md)
