# RODAS CAN model architecture

On a Controller Area Network (CAN), a high-priority message can be waiting in
a queue while a lower-priority frame occupies the bus. Each controller first
chooses which of its own messages to offer. The shared bus then arbitrates
among those offers. Before changing the queue or injecting a fault, check
which decision accounts for the delay.

The [user guide](../../src/users-guide/ch-can.rst) explains the frame
formats. The [developer guide](../../src/developers-guide/ch-can.rst)
traces one packet and the [module reference](can-anatomy.md) lists the
messages exchanged by the RODAS modules. The protocol sources live under
`src/rodas/`. They use INET interfaces and C++ namespaces such as
`inet::can`.

## 1. Which state determines the next transmission?

| Kind | What it describes | Where to look |
|---|---|---|
| Catalog | Rules shared by all nodes, including frame lengths, arbitration bits, checksums and bit stuffing. | `CanBitTiming` and the registered CAN protocol. |
| Configuration | Rates, acceptance rules, retry limits, arbitration window and fault schedules. | The NED parameters that each module reads at initialization. |
| Control | Decisions such as which packet should compete next and whether to retry a failed transmission. | The queue comparator, `CanMac`, `CanPhy` and `CanBus`. |
| Status | What is happening now, including pending bids, the bus phase, active ports and controller error counters. | The module handling the event. Observe changes through its signals. |

```mermaid
flowchart LR
    CAT["Catalog (immutable): CanBitTiming, can::protocol"]
    CFG["Configuration (init-time): bitrates, stuffingMode, acceptanceFilter, schedules"]
    CTL["Control (decisions): CanIdPacketComparator, CanMac TX/retry, CanPhy fault/overload"]
    STA["Status (runtime): MacTxState, TEC/REC/errorState, BusPhase, portActive"]

    CAT -->|"read-only rules"| CTL
    CAT -->|"read-only timing & priority"| STA
    CFG -->|"binds policy & rates"| CTL
    CFG -->|"initializes ports & timers"| STA
    STA -->|"constrains admission & ESI"| CTL
    CTL -->|"drives transitions"| STA
```

For example, consider a 24-byte CAN FD frame with bit rate switching
(`BRS = 1`). The length table gives data length code (DLC) 12, and the
frame uses CRC-21. The physical layer might be configured for 500 kbit/s
during arbitration, 2 Mbit/s for data and exact bit stuffing.

The application requests that frame with `CanReq`. The medium access
controller (`CanMac`) submits a bid through the physical layer (`CanPhy`),
which adds timing information. If the bid wins, the MAC enters
`TRANSMITTING` and the bus enters `DATA`. At a receiving node, `CanInd`
reports the data rate of 2 Mbit/s to the application.

## 2. Which component owns each decision?

Each node owns its own queue and controller state. `CanBus` owns the
shared medium. Follow the packet tags down to the queue and the typed
`CanSignal` messages from the MAC to the bus.

```mermaid
flowchart TD
    subgraph Upper["Upper Plane (Packet + Tags)"]
        APP["CanApp / IsoTp"]
        DISP["MessageDispatchers (at, li)"]
    end

    subgraph Link["Link Plane (Queueing Contract + Controller State)"]
        Q["PacketQueue (egress only; ordered by CanIdPacketComparator)"]
        MAC["CanMac (owns MacTxState, TEC/REC/errorState, CanAcceptanceFilter, currentTxFrame)"]
    end

    subgraph Phys["Physical Plane (Event-Driven Wired Medium)"]
        PHY["CanPhy (owns bitrates, stuffingMode, fault/overload schedules)"]
        BUS["CanBus (owns BusPhase, portActive, pendingBids, activeFrame)"]
    end

    APP <-->|"Packet + CanReq / CanInd + DispatchProtocolReq"| DISP
    DISP -->|"egress: Packet + CanReq + InterfaceReq"| Q
    Q -->|"IActivePacketSink / IPassivePacketSource pull"| MAC
    MAC -->|"ingress: Packet + CanInd + InterfaceInd"| DISP
    MAC <-->|"CanSignal (ARB_BID, ARB_WON/LOST, DATA_FRAME, TX_ACKED, errors, WITHDRAW/REJOIN)"| PHY
    PHY <-->|"CanSignal (timing-stamped bids, frames, PORT_CONFIG, overload)"| BUS
```

The class diagram shows the helpers used at each boundary.

```mermaid
classDiagram
    class CanBitTiming {
        <<Catalog>>
        +compareArbitrationPriority(a, b) int
        +buildFrameBitstream(header, payload, stuffing) CanFrameBitstream
        +computeFrameDuration(...) CanFrameDuration
    }

    class CanReq {
        <<ControlTag>>
        +CanFrameFormat frameFormat
        +uint32_t canId
        +bool rtr
        +bool brs
        +bool esi
    }

    class CanInd {
        <<StatusTag>>
        +CanFrameFormat frameFormat
        +uint32_t canId
        +bool acked
        +bps rxBitrate
    }

    class CanFrameHeader {
        <<WireChunk>>
        +CanFrameFormat frameFormat
        +uint32_t canId
        +uint16_t dlc
        +uint16_t payloadLength
        +bool brs
        +bool esi
    }

    class CanAcceptanceFilter {
        <<Configuration>>
        -vector~Rule~ rules
        +accepts(header) bool
    }

    class CanMac {
        <<Controller>>
        -MacTxState txState
        -bool busBusy
        -int tec
        -int rec
        -CanErrorState errorState
        #encapsulate(packet)
        #tryStartArbitration()
        #updateErrorState()
    }

    class CanPhy {
        <<Transceiver>>
        -bps nominalBitrate
        -bps fdDataBitrate
        -bps xlDataBitrate
        -CanStuffingMode stuffingMode
        -double frameErrorRate
    }

    class CanBus {
        <<Medium>>
        -BusPhase phase
        -vector~bool~ portActive
        -map~int, CanSignal~ pendingBids
        -CanSignal *activeFrame
        #resolveArbitration()
        #finishDataFrame()
    }

    class CanSignal {
        <<Signal>>
        +CanSignalType signalType
        +simtime_t frameDuration
        +simtime_t ifsDuration
        +bool activeErrorFlag
        +bool bitErrorInjected
    }

    CanMac *-- CanAcceptanceFilter
    CanMac ..> CanReq : consumes on egress
    CanMac ..> CanFrameHeader : encapsulates / decapsulates
    CanMac ..> CanInd : produces on ingress
    CanMac ..> CanSignal : exchanges with CanPhy
    CanPhy ..> CanSignal : stamps timing & faults
    CanBus ..> CanSignal : resolves & broadcasts
    CanMac ..> CanBitTiming : validates & maps DLC
    CanPhy ..> CanBitTiming : computes duration
    CanBus ..> CanBitTiming : arbitrates & detects collisions
```

* **Packet handling.** RODAS registers its protocol, header serializer,
  dissector, printer, queue comparator and SocketCAN capture helper with
  INET. A change to packet formatting belongs in these helpers.
* **Ordering and access.** `PacketQueue` uses `CanIdPacketComparator` to
  order outgoing packets. By default, `CanMac` bids with a copy and pulls
  the winning packet on confirmation of the arbitration win. A higher
  priority arrival can therefore win a later attempt. Incoming frames
  bypass the transmit queue.
* **Timing and errors.** The MAC chooses the frame, enforces retry limits
  and updates the transmit and receive error counters (TEC and REC).
  `CanPhy` calculates the frame duration and interframe space (IFS),
  applies the selected fault model and passes these details to the bus.
* **Shared bus.** `CanBus` compares competing bids, checks whether tied
  senders disagree later in the frame and determines which receivers
  can acknowledge it. Timers represent changes in the bus phase. A
  normal frame needs no separate simulation event for each bit.

## 3. Initialization and lifetime

The format rules in `CanBitTiming` survive node stops and restarts. INET's
initialization stages ensure that interfaces register before applications
start using them. The diagram shows an operational node attached to a bus.

```mermaid
sequenceDiagram
    participant Bus as CanBus
    participant Phy as CanPhy
    participant Iface as CanInterface
    participant Mac as CanMac
    participant App as CanApp

    Note over Bus,App: Stage 0: INITSTAGE_LOCAL
    Bus->>Bus: parse params, size portActive/portHasRxFaultSchedule, alloc timers
    Phy->>Phy: parse bitrates, stuffingMode, fault/overload schedules
    opt Receive fault model or timing checks enabled
        Phy-->>Bus: CAN_SIG_PORT_CONFIG (queued in FES for t=0)
    end
    Mac->>Mac: parse params, acceptanceFilter, resolve txQueue, alloc timers
    App->>App: parse params, alloc sendTimer

    Note over Iface,Mac: INITSTAGE_NETWORK_INTERFACE_CONFIGURATION
    Iface->>Iface: register NetworkInterface in InterfaceTable
    Mac->>Iface: configureNetworkInterface() (datarate, mtu=2048, broadcast)

    Note over Mac,Bus: INITSTAGE_LINK_LAYER
    Mac->>Mac: registerService(can::protocol)
    Mac->>Phy: Report port configuration and rejoin
    Phy-->>Bus: CAN_SIG_PORT_CONFIG and CAN_SIG_REJOIN

    Note over App: INITSTAGE_APPLICATION_LAYER
    App->>App: resolve interfaceId, registerProtocol(can/isotp), arm sendTimer
```

The application and MAC participate in INET lifecycle operations.
`CanPhy` and `CanBus` receive the effects through messages. A stopped
or crashed MAC sends `CAN_SIG_WITHDRAW`. On startup it sends
`CAN_SIG_REJOIN` and reports its configuration. Entering bus-off because
of errors is a different transition. The controller advertises its error
state with `CAN_SIG_PORT_CONFIG` so it can observe recovery sequences
while excluded from normal traffic.

Consider two nodes, A and B. If B crashes while A is sending and before
the acknowledgement slot, A has no eligible receiver left. It sees
`CAN_SIG_ACK_ERROR`. If A is the sole transmitter and crashes mid-frame,
the bus instead cancels that transmission and its pending timers and
reports the idle bus to the remaining nodes.

| Owner | State that must follow the operation |
|---|---|
| `CanMac` | On stop or crash, clear the current transmit frame, receive buffer and retry bookkeeping. Cancel the suspension and receive-drain timers. |
| `CanPhy` | Manage the overload burst timer. A MAC stop does not directly cancel this PHY timer. |
| `CanBus` | Remove bids from a withdrawn port. Track the active frame, remaining winners, arbitration notifications, frame timing and idle bits for recovery. |

## 4. Derived state follows its inputs

Use the following table to identify when a value needs recalculating.

| Derived value | Authoritative inputs | Derivation point | Lifetime |
| --- | --- | --- | --- |
| **Queue priority order** | `CanReq` (or `CanFrameHeader`) on queued packets | `CanIdPacketComparator` → `CanBitTiming::compareArbitrationPriority` | Evaluated on queue insertion and comparison |
| **Frame duration and IFS** | `CanFrameHeader`, payload bytes, `nominalBitrate`, `fdDataBitrate`, `xlDataBitrate`, `stuffingMode` | `CanPhy` → `CanBitTiming::computeFrameDuration` on each `CAN_SIG_ARB_BID` | Carried on that `CanSignal` for one arbitration/transmission attempt |
| **Tied-winner collision offset** | Encapsulated `CanFrameHeader` + payload of tied co-winners and their data-phase bitrates | `CanBus::resolveArbitration` → `CanBitTiming::buildFrameBitstream` and `computeBitOffsetTime` | Used only to arm `errorAbortTimer` for that tied round |
| **CAN FD `ESI` header flag** | `CanReq::getEsi()` (`currentTxRequestedEsi`) and `CanMac::errorState == CAN_ERROR_PASSIVE` | `CanMac::encapsulate` and `CanMac::tryStartArbitration` | Re-synchronized on every retransmission bid while preserving explicit `CanReq::esi` |
| **`CanMac::errorState`** | TEC above 255 causes bus-off. Otherwise either counter at 128 or higher makes the controller error passive. | `CanMac::updateErrorState` and the bus-off recovery handler | Until the next counter update or recovery |
| **SocketCAN PCAP record bytes** | `CanFrameHeader` + payload bytes | `CanFrameHeaderSerializer` and `CanSocketCanPcapRecorderHelper::tryConvertToLinkType` (`16 B` CC, `72 B` FD, `12 + L B` XL) | Transient converted `Packet` for one PCAP write |

For example, a CAN FD frame can be prepared while its sender is error
active. If repeated errors raise TEC to 128, the sender becomes error
passive. Its next bid must carry the new error state indicator (ESI).
The MAC sets this bit if the sender is passive or the application
explicitly requested it. Reusing the first header unchanged would hide
the state change.

## 5. What can a listener observe?

`CanSignal` is a protocol message that travels through wired gates.
An OMNeT++ signal is a notification to subscribed listeners. Statistics
and capture recorders use these notifications without directing the
bus arbitration.

One notification also matters to the ISO-TP transport protocol. After an
acknowledged transmission or internal loopback, the MAC emits
`canTransmissionConfirmed` with the packet's tree ID, which identifies
copies of the same original packet. `IsoTp` matches it to the outstanding
frame before starting a peer timeout or measuring separation between
Consecutive Frames. An early grant from the receiver leaves the local
transmission deadline in force.

```mermaid
flowchart LR
    subgraph ControlPlane["Protocol Message Plane (wired gates)"]
        M1["CanApp / IsoTp"] <-->|"Packet + CanReq/CanInd"| M2["CanMac"]
        M2 <-->|"CanSignal"| M3["CanPhy"]
        M3 <-->|"CanSignal"| M4["CanBus"]
    end

    subgraph ObserverPlane["Statistics and capture listeners"]
        STAT["OMNeT++ @statistic recorders"]
        PCAP["PcapRecorder + CanSocketCanPcapRecorderHelper"]
    end

    M2 -.->|"canTransmissionConfirmed (ISO-TP only)"| M1
    M1 -.->|"packetSent, packetReceived"| STAT
    M2 -.->|"canArbitrationLost, canErrorStateChanged, canTecChanged, canRecChanged, packetDropped, packetSentToUpper"| STAT
    M2 -.->|"packetSentToLower, packetReceivedFromLower"| PCAP
    M2 -.->|"packetSentToLower, packetReceivedFromLower"| STAT
    M4 -.->|"packetReceived"| STAT
```

| Signal | Publisher | Emission condition | Consumers |
| --- | --- | --- | --- |
| `packetSent`, `packetReceived` | `CanApp` | Application sends or receives a packet | `@statistic` |
| `canTransmissionConfirmed` | `CanMac` | Successful transmission or internal loopback | `IsoTp` |
| `packetSentToLower` | `CanMac` | `CAN_SIG_ARB_WON` confirms transmission start while `CanFrameHeader` is still attached | `@statistic`, `PcapRecorder` |
| `packetReceivedFromLower` | `CanMac` | `CAN_SIG_DATA_FRAME` arrives, before `CanAcceptanceFilter` and decapsulation | `@statistic`, `PcapRecorder` |
| `packetSentToUpper` | `CanMac` (via `LayeredProtocolBase::sendUp`) | Accepted frame is decapsulated and sent up | `@statistic` |
| `packetDropped` | `CanMac` | For example, an overflow, an exhausted transmission retry limit or a bus-off drop | `@statistic` |
| `canArbitrationLost` | `CanMac` | `CAN_SIG_ARB_LOST` arrives | `@statistic` |
| `canTecChanged`, `canRecChanged` | `CanMac` | `tec` or `rec` changes value, or resets on Bus-Off recovery | `@statistic` |
| `canErrorStateChanged` | `CanMac` | `errorState` transitions in `updateErrorState()` or recovers from `CAN_BUS_OFF` | `@statistic` |
| `packetReceived` | `CanBus` | The bus reports a frame delivery event | `@statistic` |

A sender-side capture records `packetSentToLower` when the MAC wins
arbitration. A later error can still prevent delivery. A receiver-side
capture records `packetReceivedFromLower` before the acceptance filter.
For example, the [filtering showcase](../../../showcases/can/filtering/doc/index.rst)
presents 190 frames to the legacy controller, but its application accepts
only 20. Use application counts when the question is what data the
application actually received.
