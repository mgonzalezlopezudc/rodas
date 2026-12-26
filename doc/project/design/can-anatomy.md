# How a CAN frame travels through RODAS

A sender can report success even when the receiving application never sees the
frame. On a Controller Area Network (CAN), the electronic control units (ECUs)
share a bus. A receiving controller can acknowledge a frame and still filter
it out.

To trace a missing frame, check where it last appeared. Did the application
submit it? Did the controller win access to the bus? Did the receiving
controller pass it to its application?

Use the [user guide](../../src/users-guide/ch-can.rst) to configure a
network and the [developer guide](../../src/developers-guide/ch-can.rst) to
choose a measurement point. The [architecture](can-model-architecture.md)
explains state ownership. The [CAN conformance audit](../evidence/model/can/conformance.md)
is a dated record of clause coverage and limitations.

The tables use these paths relative to `src/rodas/`. C++ names such as
`inet::can` refer to the namespace used by the RODAS implementation.

| Abbreviation | Source directory |
|---|---|
| `node/` | `node/can/` |
| `app/` | `applications/canapp/` |
| `common/`, `contract/`, `mac/` | The corresponding directories under `linklayer/can/` |
| `phy/` | `physicallayer/wired/can/` |

The optional ISO-TP transport layer splits long application messages into
CAN frames. Its implementation and tags live in `transportlayer/isotp/`
and `transportlayer/contract/isotp/`.

## 1. The node, interface, and bus at a glance

Follow one outgoing packet from `CanApp` through the two INET message
dispatchers to a `CanInterface`. Its queue selects a candidate frame.
The medium access controller (`CanMac`) competes for the bus through the
physical layer (`CanPhy`). All nodes attach to a shared `CanBus`, which
resolves arbitration, acknowledgements and errors. It schedules significant
events while accounting for the timing of individual bits.

```mermaid
flowchart TD
    subgraph Node["CanNode (extends NodeBase)"]
        IFT["interfaceTable: InterfaceTable"]
        PCAP["pcapRecorder[]: PcapRecorder (optional)"]
        APP["app[]: IApp (default CanApp)"]
        AT["at: MessageDispatcher"]
        ISOTP["isotp: IProtocolLayer (optional)"]
        LI["li: MessageDispatcher"]

        subgraph NIC["can[i]: CanInterface (extends NetworkInterface)"]
            ETC["egressTC: ITrafficConditioner (optional)"]
            ITC["ingressTC: ITrafficConditioner (optional)"]
            Q["queue: IPacketQueue (CanIdPacketComparator)"]
            MAC["mac: CanMac (owns CanAcceptanceFilter)"]
            PHY["phy: CanPhy"]
        end

        APP <-->|"Packet + CanReq/CanInd or IsoTpReq/IsoTpInd"| AT
        AT <-->|"if !exists(isotp)"| LI
        AT <-->|"if exists(isotp)"| ISOTP
        ISOTP <-->|"Packet + CanReq/CanInd"| LI
        LI -->|"upperLayerIn"| ETC
        ETC --> Q
        LI -->|"if !exists(egressTC)"| Q
        Q -->|"pull (IActivePacketSink)"| MAC
        MAC -->|"upperLayerOut"| ITC
        ITC --> LI
        MAC -->|"if !exists(ingressTC)"| LI
        MAC <-->|"CanSignal (bids, frames, errors, withdraw/rejoin)"| PHY
    end

    BUS["CanBus (shared medium, port[])"]
    OTHER["Other CanNode instances"]

    PHY <-->|"phys <-> cang[i] <-> port[k] (CanSignal)"| BUS
    BUS <-->|"port[j] (CanSignal)"| OTHER
    MAC -.->|"packetSentToLower / packetReceivedFromLower"| PCAP
```

### 1.1 `CanNode` submodules

| Slot | Default type | Replaceable | Responsibility |
| --- | --- | --- | --- |
| `interfaceTable` | `InterfaceTable` | no | Holds the node's `NetworkInterface` entries so apps and dispatchers resolve `can0`, `can1`, and so on by name or ID. |
| `pcapRecorder[]` | `PcapRecorder` | no (count `numPcapRecorders`, defaults to `1` when `recordPcap` is true) | Subscribes to `packetSentToLower` and `packetReceivedFromLower` on `can[*]` and writes LINKTYPE_CAN_SOCKETCAN (DLT 227) captures via `CanSocketCanPcapRecorderHelper`. |
| `app[]` | `CanApp` | yes (`like IApp`) | Generates periodic or burst CAN traffic, replies to matching remote transmission requests (RTR) when enabled, or targets ISO-TP. |
| `at` | `MessageDispatcher` | no | Dispatches packets between applications and `isotp` (or directly to `li` when `isotp` is omitted) by `DispatchProtocolReq` and protocol registrations. |
| `isotp` | omitted (`""`) | yes (`like IProtocolLayer`) | Optional ISO 15765-2 transport layer inserted between `at` and `li` when its `typename` is non-empty. |
| `li` | `MessageDispatcher` | no | Dispatches link-layer packets between `at`/`isotp` and the `can[]` interfaces by `DispatchProtocolReq` and `InterfaceReq`. |
| `can[]` | `CanInterface` | yes (`like ICanInterface`) | Network interface instances, sized to `sizeof(cang)` (defaults to `numCanInterfaces = 1`). |

### 1.2 `CanInterface` submodules

| Slot | Default type | Replaceable | Responsibility |
| --- | --- | --- | --- |
| `egressTC` | omitted (`""`) | yes (`like ITrafficConditioner`) | Optional egress conditioning ahead of `queue`. |
| `ingressTC` | omitted (`""`) | yes (`like ITrafficConditioner`) | Optional ingress conditioning after `mac`. |
| `queue` | `PacketQueue` | yes (`like IPacketQueue`) | Buffers outbound packets in strict on-wire CAN arbitration priority order using `inet::can::CanIdPacketComparator` (`packetCapacity = 1000`). |
| `mac` | `CanMac` | yes (`like ICanMac`) | Encapsulates/decapsulates `CanFrameHeader`, bids for access to the bus and manages retries, applies `CanAcceptanceFilter`, and runs ISO 11898-1:2024 Clause 8.1.4 error confinement. |
| `phy` | `CanPhy` | yes (`like ICanPhy`) | Records rates, frame duration and interframe space (IFS) onto `CanSignal` messages, handles optional TX/RX fault and overload schedules, and bridges `mac` to `CanBus`. |

Set `CanInterface.bitrate` once. By default it supplies both `mac.bitrate`
and `phy.nominalBitrate` (500 kbit/s). The node also supplies the path to
the shared interface table and configures the capture helper for CAN.

## 2. The means of communication

The first three rows describe the packet path. The rest explain how a
module locates its peers, reports events or schedules future work.

| Means | In the code | Used for |
| --- | --- | --- |
| **Packet on a gate** | `send(packet, ...)` with tags (`CanReq`, `CanInd`, `DispatchProtocolReq`, `InterfaceReq`, `InterfaceInd`, `PacketProtocolTag`) | `CanApp` ↔ `at` ↔ (`isotp`) ↔ `li` ↔ `CanInterface` (`egressTC`/`queue`/`mac`/`ingressTC`) |
| **Queueing pull contract** | `CanMac` implements `IActivePacketSink`. `PacketQueue` notifies `handleCanPullPacketChanged` and `CanMac` pulls with `txQueue->pullPacket(...)` | `queue` → `CanMac` |
| **`CanSignal` packet on a gate** | `CanSignal` (`phy/CanSignal.msg`) carrying `CanSignalType`, timing fields, fault flags, and optionally an encapsulated `Packet` | `CanMac` ↔ `CanPhy` ↔ `CanBus` |
| **Direct typed call** | `IInterfaceTable::findInterfaceByName`, `CanBitTiming::*` static helpers, `CanAcceptanceFilter::accepts` | Interface lookup in `CanApp`, timing/CRC/priority calculations in `CanApp`/`CanIdPacketComparator`/`CanMac`/`CanPhy`/`CanBus`, filtering in `CanMac` |
| **Protocol registration** | `registerProtocol` (`CanApp`) and `registerService` (`CanMac`) via `IProtocolRegistrationListener` | Wiring `at` and `li` `MessageDispatcher` tables without hardcoded gate indices |
| **Signal** | `emit` on `@signal` declarations | Statistics collection (`canArbitrationLost`, `canErrorStateChanged`, `canTecChanged`, `canRecChanged`, packet counts) and `PcapRecorder` capture (`packetSentToLower`, `packetReceivedFromLower`) |
| **Self-message timer** | A module schedules its own `cMessage` or `ClockEvent`. | Application releases and replies, MAC receive and suspension timers, PHY overload bursts, bus arbitration, acknowledgements and recovery. |

## 3. The parts and their responsibilities

The class diagram below shows the primary C++ module and helper classes, their INET base classes and interfaces, ownership, and key collaborations.

```mermaid
classDiagram
    class ApplicationBase
    class MacProtocolBase
    class SimpleModule
    class IMacProtocol {
        <<interface>>
    }
    class IActivePacketSink {
        <<interface>>
        +getProvider(gate) IPassivePacketSource
        +handleCanPullPacketChanged(gate)
    }
    class IPassivePacketSource {
        <<interface>>
        +canPullSomePacket(gate) bool
        +pullPacket(gate) Packet
    }

    class CanApp {
        -CanFrameFormat frameFormat
        -uint32_t canId
        -bool rtr
        -bool autoReplyRtr
        -bool useIsoTp
        -ClockEvent* sendTimer
        +handleMessageWhenUp(msg)
        #sendCanFrame(overrideRtr, rtrVal, overrideLen, overrideDlc, overrideFormat)
    }

    class CanMac {
        -MacTxState txState
        -bool busBusy
        -int tec
        -int rec
        -CanErrorState errorState
        -int retransmissionLimit
        -cMessage* suspendTimer
        -int busOffRecessiveSeqCount
        -cMessage* rxDrainTimer
        #tryStartArbitration()
        #encapsulate(packet)
        #handleReceivedFrame(frame, rxBitrate)
        #updateErrorState()
    }

    class CanAcceptanceFilter {
        -vector~Rule~ rules
        +parseRules(spec)
        +accepts(header) bool
    }

    class CanPhy {
        -bps nominalBitrate
        -bps fdDataBitrate
        -bps xlDataBitrate
        -CanStuffingMode stuffingMode
        -double frameErrorRate
        -cMessage* overloadBurstTimer
        #handleMessage(msg)
        #evaluateFault(nNomBits, nDataBits, outBitPos, isTx) bool
    }

    class CanBus {
        -BusPhase phase
        -simtime_t arbitrationWindow
        -bps nominalBitrate
        -vector~bool~ portActive
        -map~int, CanSignal~ pendingBids
        -CanSignal *activeFrame
        #resolveArbitration()
        #finishDataFrame()
        #startErrorOrOverload(...)
    }

    class CanBitTiming {
        <<utility>>
        +dlcToLength(format, dlc) uint16_t
        +lengthToDlc(format, len) uint16_t
        +compareArbitrationPriority(a, b) int
        +buildFrameBitstream(header, payload, stuffing) CanFrameBitstream
        +computeFrameDuration(...) CanFrameDuration
    }

    ApplicationBase <|-- CanApp
    MacProtocolBase <|-- CanMac
    IMacProtocol <|.. CanMac
    IActivePacketSink <|.. CanMac
    SimpleModule <|-- CanPhy
    SimpleModule <|-- CanBus

    CanMac *-- CanAcceptanceFilter : owns
    CanMac --> IPassivePacketSource : pulls from txQueue
    CanApp ..> CanBitTiming : uses
    CanMac ..> CanBitTiming : uses
    CanPhy ..> CanBitTiming : uses
    CanBus ..> CanBitTiming : uses
```

### 3.1 Node and application

| Part | Files | Responsibility |
| --- | --- | --- |
| `CanNode` | `node/CanNode.ned` | Compound ECU node extending `NodeBase`. Composes `InterfaceTable`, optional `PcapRecorder`, `app[]`, `at`, optional `isotp`, `li`, and `can[]`. |
| `CanApp` | `app/CanApp.{ned,h,cc}` | Extends `ApplicationBase`. Periodically emits CAN packets (`sendTimer`, `startTime`, `stopTime`, `sendInterval`, `sendCount`) tagged with `CanReq` (or `IsoTpReq` when `useIsoTp` is true), counts received packets, and optionally answers received Remote frames (`autoReplyRtr`) matching its `canId` with a Data frame (`rtr = false`). |

### 3.2 Common protocol artifacts

| Part | Files | Responsibility |
| --- | --- | --- |
| `can::protocol` | `common/CanProtocol.{h,cc}` | Self-registers `const Protocol protocol("can", "CAN", Protocol::LinkLayer)` in `inet::Protocol` without editing core `Protocol.h`. |
| `CanFrameHeader` | `common/CanFrameHeader.msg` | `FieldsChunk` (`8 B` for Classical CAN and CAN FD, `12 B` for CAN XL) storing `CanFrameFormat`, `canId`, flags (`rtr`, `ide`, `fdf`, `brs`, `esi`, `err`, `xlf`, `sec`, `rrs`), CAN XL fields (`sdt`, `vcid`, `af`), `dlc`, `payloadLength`, `headerCrc`, and `crc`. Also defines `CanFrameFormat` and `CanErrorState`. |
| `CanTag` | `common/CanTag.msg` | Defines `CanErrorType`, `CanTag`, `CanReq` (upper → MAC), `CanInd` (MAC → upper, adding `acked` and `rxBitrate`), and `CanErrorInd` (declared for controller/bus error reporting). |
| `CanBitTiming` | `common/CanBitTiming.{h,cc}` | Converts data length codes (DLC) to byte counts, compares arbitration keys, computes checksums (CRCs), builds the stuffed bitstream and calculates bit offsets and frame duration. |
| `CanLatestValueQueue` | `common/CanLatestValueQueue.{ned,h,cc}` | Replaces queued updates with the same arbitration priority when a newer value arrives. |
| `CanIdPacketComparator` | `common/CanIdPacketComparator.{h,cc}` | Registers `compareCanPackets` with `Register_Packet_Comparator_Function`. Extracts `CanArbitrationKey` from `CanReq` (or an already-encapsulated `CanFrameHeader`) and delegates to `CanBitTiming::compareArbitrationPriority` so `PacketQueue` dequeues the highest-priority frame first. |
| `CanFrameHeaderSerializer` | `common/CanFrameHeaderSerializer.{h,cc}` | Registers with `ChunkSerializerRegistry`. Serializes and deserializes `CanFrameHeader` to/from SocketCAN DLT 227 capture format (`8 B` CC/FD header or `12 B` CAN XL header, including `len8_dlc` for Classical CAN). |
| `CanProtocolDissector` | `common/CanProtocolDissector.{h,cc}` | Registers for `&can::protocol`. Pops `CanFrameHeader`, visits it, and hands remaining payload bytes to `&Protocol::unknown`. |
| `CanProtocolPrinter` | `common/CanProtocolPrinter.{h,cc}` | Registers for `&can::protocol`. Formats frame variant, hex ID, payload length, and active flags (`RTR`, `BRS`, `ESI`, `vcid`, `sdt`) for packet logs and Qtenv. |
| `CanSocketCanPcapRecorderHelper` | `common/CanSocketCanPcapRecorderHelper.{h,cc}` | Registers with `Register_Class` for `PcapRecorder`. Maps `can::protocol` to `LINKTYPE_CAN_SOCKETCAN` and converts frames by padding Classical CAN records to `16 B` (`struct can_frame`), CAN FD records to `72 B` (`struct canfd_frame`), and leaving CAN XL records at `12 + payloadLength` bytes. |

The class diagram below shows the packet header, metadata tags, physical-layer signal, and INET packet-tooling classes registered for `can::protocol`.

```mermaid
classDiagram
    class FieldsChunk
    class TagBase
    class cPacket
    class FieldsChunkSerializer
    class ProtocolDissector
    class ProtocolPrinter
    class PcapRecorderIHelper {
        <<interface>>
    }

    class CanFrameHeader {
        +CanFrameFormat frameFormat
        +uint32_t canId
        +bool rtr
        +bool ide
        +bool fdf
        +bool brs
        +bool esi
        +bool xlf
        +uint8_t sdt
        +uint8_t vcid
        +uint32_t af
        +uint16_t dlc
        +uint16_t payloadLength
    }

    class CanTag {
        +CanFrameFormat frameFormat
        +uint32_t canId
        +bool rtr
        +bool brs
        +bool esi
        +uint8_t sdt
        +uint8_t vcid
        +uint32_t af
        +uint16_t dlc
    }

    class CanReq
    class CanInd {
        +bool acked
        +bps rxBitrate
    }
    class CanErrorInd {
        +CanErrorType errorType
        +CanErrorState errorState
        +int tec
        +int rec
    }

    class CanSignal {
        +CanSignalType signalType
        +CanFrameFormat frameFormat
        +uint32_t canId
        +bps nominalBitrate
        +bps fdDataBitrate
        +bps xlDataBitrate
        +simtime_t frameDuration
        +simtime_t ifsDuration
        +bool activeErrorFlag
        +bool bitErrorInjected
        +CanErrorType errorType
    }

    class CanFrameHeaderSerializer {
        #serializeFields(stream, chunk)
        #deserializeFields(stream, typeInfo)
    }
    class CanProtocolDissector {
        +dissect(packet, protocol, callback)
    }
    class CanProtocolPrinter {
        +print(chunk, protocol, options, context)
    }
    class CanSocketCanPcapRecorderHelper {
        +protocolToLinkType(protocol) PcapLinkType
        +tryConvertToLinkType(...) Packet
    }

    FieldsChunk <|-- CanFrameHeader
    TagBase <|-- CanTag
    CanTag <|-- CanReq
    CanTag <|-- CanInd
    TagBase <|-- CanErrorInd
    cPacket <|-- CanSignal

    FieldsChunkSerializer <|-- CanFrameHeaderSerializer
    ProtocolDissector <|-- CanProtocolDissector
    ProtocolPrinter <|-- CanProtocolPrinter
    PcapRecorderIHelper <|.. CanSocketCanPcapRecorderHelper

    CanFrameHeaderSerializer ..> CanFrameHeader : serializes
    CanProtocolDissector ..> CanFrameHeader : dissects
    CanProtocolPrinter ..> CanFrameHeader : formats
    CanSocketCanPcapRecorderHelper ..> CanFrameHeader : pads for SocketCAN
```

**How arbitration priority works across formats.** The model compares the
bits in transmission order, most significant first. At the first
difference a dominant zero wins over a recessive one. Comparing the
integer identifiers alone misses the extra format and request bits.

Consider these frames with the same 11-bit prefix, `0x100`. The table
lists them from highest to lowest priority, following
`CanBitTiming::compareArbitrationPriority`.

| Frame | Next bits compared | Why it precedes the next row |
|---|---|---|
| Classical base data (`CBFF`) | `0 0 0` | The reserved bit is zero where FD sets its format bit. |
| FD base data (`FBFF`) | `0 0 1 0` | The fourth bit is zero where XL identifies its format. |
| CAN XL | `0 0 1 1` | The first zero wins against a remote request. |
| Classical base remote request | `1 0 0` | The second bit indicates a base frame. |
| Extended frame, e.g. `CEFF` identifier `0x04000001` | `1 1` followed by the remaining identifier bits | Further bits decide between extended frames. |

The default queue comparator and `CanBus::resolveArbitration` use the
same rule. The queue applies it to one node's waiting packets. The bus
applies it to the bids from different nodes.

### 3.3 Interface and MAC

| Part | Files | Responsibility |
| --- | --- | --- |
| `CanInterface` | `src/rodas/linklayer/can/CanInterface.ned`, `contract/ICanInterface.ned` | Compound `NetworkInterface` wiring optional `egressTC`/`ingressTC`, `queue`, `mac`, and `phy`. |
| `CanAcceptanceFilter` | `mac/CanAcceptanceFilter.{h,cc}` | Plain C++ object owned by `CanMac`. Parses comma/semicolon-separated `id/mask` or CAN XL `id/mask@vcid/vcidMask:af/afMask` rules and evaluates SocketCAN mask matching `(rxId & mask) == (id & mask)`. An empty rule list accepts every frame (promiscuous). |
| `CanMac` | `mac/CanMac.{ned,h,cc}`, `contract/ICanMac.ned` | Builds the frame header, bids for the bus, handles transmission errors, filters incoming frames and manages receive buffering. |

The MAC implements `IActivePacketSink` and extends `MacProtocolBase`.
Set `controllerCapability` to `canClassic`, `canFdTolerant`, `canFd` or
`canXl` to select the formats it understands. `listenOnlyMode` and
`loopbackMode` control whether and where the MAC transmits. The receive
queue uses `rxBufferCapacity`, `rxDrainInterval` and `rxOverflowPolicy`.

**Acceptance filter examples.** `CanMac.acceptanceFilter` accepts a list of rules where a frame passes if *any* rule matches. For example, `"0x200/0x7F0, 0x305"` accepts Classical or FD frames with IDs `0x200` through `0x20F` as well as exact ID `0x305` (an omitted mask defaults to `0x1FFFFFFF`). For CAN XL frames, `"0x100/0x7FF@0x02/0xFF:0x12340000/0xFFFF0000"` requires Priority ID `0x100`, `vcid == 0x02`, and upper 16 bits of the 32-bit Acceptance Field equal to `0x1234`.

Read the two state machines together. `MacTxState` tracks the current
attempt. `CanErrorState` tracks longer-term error confinement using the
transmit and receive error counters (TEC and REC). An error passive
controller can still communicate. A bus-off controller is isolated.

```mermaid
stateDiagram-v2
    state "CanMac TX State (MacTxState)" as TxSM {
        [*] --> IDLE
        IDLE --> BIDDING: tryStartArbitration() sends ARB_BID
        BIDDING --> TRANSMITTING: CAN_SIG_ARB_WON
        BIDDING --> WAITING_BUS_IDLE: CAN_SIG_ARB_LOST or CAN_SIG_ARB_DEFERRED
        BIDDING --> IDLE: BUS_OFF
        TRANSMITTING --> IDLE: CAN_SIG_TX_ACKED or BUS_OFF
        TRANSMITTING --> WAITING_BUS_IDLE: retry permitted after transmission error
        TRANSMITTING --> IDLE: retry limit reached
        WAITING_BUS_IDLE --> IDLE: CAN_SIG_BUS_IDLE (then tryStartArbitration)
    }

    state "CanMac Error Confinement (CanErrorState)" as ErrSM {
        [*] --> CAN_ERROR_ACTIVE
        CAN_ERROR_ACTIVE --> CAN_ERROR_PASSIVE: TEC >= 128 or REC >= 128
        CAN_ERROR_PASSIVE --> CAN_ERROR_ACTIVE: TEC < 128 and REC < 128
        CAN_ERROR_PASSIVE --> CAN_BUS_OFF: TEC > 255 (report state with PORT_CONFIG)
        CAN_BUS_OFF --> CAN_ERROR_ACTIVE: 128 x 11 recessive bits via CAN_SIG_RECESSIVE_SEQ (TEC=0, REC=0)
    }
```

### 3.4 Physical layer and shared bus

| Part | Files | Responsibility |
| --- | --- | --- |
| `CanSignal` | `phy/CanSignal.msg` | OMNeT++ `packet` carrying `CanSignalType`, arbitration metadata, nominal/FD/XL bitrates, computed `frameDuration` and `ifsDuration`, error/fault metadata, and optionally an encapsulated `Packet`. |
| `CanPhy` | `phy/CanPhy.{ned,h,cc}`, `phy/ICanPhy.ned` | Calculates frame and intermission durations and applies transmit, receive or overload fault schedules. |
| `CanBus` | `phy/CanBus.{ned,h,cc}`, `phy/ICanBus.ned` | Collects bids, resolves arbitration and ties, determines eligible acknowledgements and controls bus timing during errors and recovery. |

**Bit stuffing and transmission time.** In regions that use dynamic bit
stuffing, the sender inserts a complementary bit after five equal bits.
`CanPhy.stuffingMode` selects how `CanBitTiming` counts them. The default
`exact` mode uses the encoded bits, including the CRC. `average` and
`worst-case` estimate the number of extra bits. `none` omits dynamic
stuff bits but retains fixed bits in the FD checksum and XL data phase.

The [bit stuffing showcase](../../../showcases/can/bitstuffing/doc/index.rst)
measures from the application release at 1 ms to the first recorded
reception. These intervals exclude the following intermission. For example,
in `ClassicalNone` the first release is at 1 ms. The receiver accepts
the frame at 1.214 ms, after the penultimate end-of-frame bit. At
500 kbit/s the final bit takes 2 µs and the three-bit intermission takes
6 µs. The next queued frame therefore starts at 1.222 ms and reaches the
receiver at 1.436 ms. The interval between receptions is 222 µs.

| Frame | Nominal / data rate | `none` | `exact` with `0xaa` | `exact` with `0x00` |
|---|---|---:|---:|---:|
| Classical base, 8 bytes | 500 / 500 kbit/s | 214 µs | 218 µs | 244 µs |
| FD base, 64 bytes with bit rate switching | 500 kbit/s / 2 Mbit/s | 325 µs | 329 µs | 380 µs |
| XL, 2,048 bytes | 500 kbit/s / 10 Mbit/s | 1,874 µs | 1,878 µs | 1,878 µs |

For a different schedule check `sampleAlignedBrs` and the data sample
point as well as both rates. For repeatable faults, choose the one-based
frame numbers in `errorFrameSchedule`, `rxErrorFrameSchedule` or
`overloadFrameSchedule`. The [PHY parameters](../../../src/rodas/physicallayer/wired/can/CanPhy.ned)
also describe random faults, timing checks and transmitter delay compensation.

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> ARBITRATION: first CAN_SIG_ARB_BID (arm arbTimer = arbitrationWindow)
    ARBITRATION --> IDLE: arbTimer with no remaining bids
    ARBITRATION --> DATA: resolveArbitration() picks winner(s)
    ARBITRATION --> ERROR_OVERLOAD: external CAN_SIG_ERROR_FRAME
    DATA --> IFS: successful frame ends
    DATA --> ERROR_OVERLOAD: active error flag after missing ACK
    DATA --> ERROR_OVERLOAD: errorAbortTimer (tied mismatch or injected TX bit error)
    DATA --> ERROR_OVERLOAD: active CAN_SIG_ERROR_FRAME from receiver
    DATA --> IDLE: last active winner sends CAN_SIG_WITHDRAW (broadcast BUS_IDLE)
    ERROR_OVERLOAD --> IFS: errorEndTimer (14..20 nominal bits)
    IFS --> ERROR_OVERLOAD: CAN_SIG_OVERLOAD_FRAME (count < 2) or CAN_SIG_ERROR_FRAME
    IFS --> IDLE: ifsTimer (3 nominal bits, broadcast BUS_IDLE)
```

## 4. Communication paths

### 4.1 Upper layer, dispatchers, queue, and MAC

The diagram below traces how a packet's chunks and metadata tags transform as it travels from a sending `CanApp`, across `CanBus`, and up into a receiving `CanApp`.

```mermaid
flowchart LR
    A["CanApp (TX): BytesChunk + CanReq + DispatchProtocolReq + InterfaceReq"]
    Q["PacketQueue: ordered by CanIdPacketComparator (reads CanReq)"]
    M1["CanMac (TX): removes CanReq, prepends CanFrameHeader, sets PacketProtocolTag"]
    P1["CanPhy (TX): wraps Packet in CanSignal (ARB_BID + duration + IFS)"]
    B["CanBus: resolves arbitration, delivers DATA_FRAME to peers"]
    M2["CanMac (RX): filters, pops CanFrameHeader, adds CanInd + InterfaceInd"]
    A2["CanApp (RX): reads BytesChunk + CanInd"]

    A --> Q --> M1 --> P1 --> B --> M2 --> A2
```

**Sending.** `CanApp` tags its payload with the creation time. Direct CAN
traffic carries `CanReq`, a protocol request for CAN and the outgoing
interface ID. A remote request carries no data. With `useIsoTp`, the
application sends `IsoTpReq` to the transport layer. `IsoTp` then supplies
a separate `CanReq` for each CAN frame.

Packets enter the interface through the optional outgoing traffic
conditioner and wait in the priority queue. When the bus is available,
`tryStartArbitration` prepares a bid. With the default
`reselectOnRetry = true`, it examines the head of the queue, encapsulates
a copy and submits the bid. On a win it pulls the original packet. On
a loss it can select a different packet next time. With reselection
disabled, the MAC pulls the original before bidding and retains it in
`currentTxFrame`.

A lost bid leaves the frame eligible to compete again. A transmission
that fails after winning arbitration consumes the error retry budget.
`oneShotMode = true` sets `retransmissionLimit` to zero, so that a failed
transmission is discarded. The [one-shot comparison](../../../showcases/can/rtroneshot/doc/index.rst)
shows why this setting leaves the lost-bid count unchanged.

**Receiving.** The MAC reports `packetReceivedFromLower` before applying
`CanAcceptanceFilter`. For an accepted frame, it removes `CanFrameHeader`,
attaches `CanInd` and the interface and dispatch tags, and passes the
payload up through the optional receive buffer and traffic conditioner.
The `li` dispatcher routes the packet to the registered receiver. A direct
CAN application gets a frame payload. An ISO-TP application gets a
reassembled message.

### 4.2 MAC, PHY, and Bus

All traffic between `CanMac`, `CanPhy`, and `CanBus` travels as `CanSignal` messages. The table lists every `CanSignalType` that has active runtime producers and consumers.

| Signal type | Direction | Payload / key fields | Effect |
| --- | --- | --- | --- |
| `CAN_SIG_PORT_CONFIG` | `CanMac` via `CanPhy`, or `CanPhy` → `CanBus` | Controller capabilities, error state, restart request, PHY rates and timing options | Reports how this port may participate, including whether it needs local fault notifications. |
| `CAN_SIG_ARB_BID` | `CanMac` → `CanPhy` → `CanBus` | Encapsulated `Packet`. `CanPhy` adds bitrates, frame bits, duration and fault information | Enters arbitration on `CanBus` or is deferred if the bus is busy. |
| `CAN_SIG_ARB_WON` | `CanBus` → `CanPhy` → `CanMac` | `nominalBitrate` | Moves `CanMac` to `TRANSMITTING`, sets `busBusy = true`, and emits `packetSentToLower`. |
| `CAN_SIG_ARB_LOST` | `CanBus` → `CanPhy` → `CanMac` | `nominalBitrate` | Records lost arbitration and keeps the frame for re-arbitration after IFS. |
| `CAN_SIG_ARB_DEFERRED` | `CanBus` → `CanPhy` → `CanMac` | `nominalBitrate` | Keeps the frame pending until the bus is idle. |
| `CAN_SIG_FRAME_START` | `CanBus` → `CanPhy` | `frameFormat`, `canId`, `nominalBitrate` | Sent only to ports with `portHasRxFaultSchedule`. `CanPhy` increments `rxStartCount` and may send `CAN_SIG_RX_ERROR_IND` to `CanMac`. |
| `CAN_SIG_RX_ERROR_IND` | `CanPhy` or `CanBus` via `CanPhy` → `CanMac` | Error type and detector | The receiver accounts for a local error and signals it according to its mode and error state. |
| `CAN_SIG_DATA_FRAME` | `CanBus` → `CanPhy` → `CanMac` | Encapsulated `Packet` and bitrates | Delivered to eligible, error-free receiver ports. `CanPhy` may also trigger an Overload burst on `CanBus`. |
| `CAN_SIG_TX_ACKED` | `CanBus` → `CanPhy` → `CanMac` | Transmission result | Completes the send, updates the error counter and emits `canTransmissionConfirmed`. If suspension is required, the eight-bit wait starts after intermission. |
| `CAN_SIG_ACK_ERROR` | `CanBus` → `CanPhy` → `CanMac` | `nominalBitrate`, error flag state | Sent upon leaving an unacknowledged ACK slot. The transmitter applies the configured retry limit, suspend transmission and error-confinement rules. |
| `CAN_SIG_ERROR_FRAME` | `CanMac` ↔ `CanPhy` ↔ `CanBus` | Error type, detector and flag type | An active flag can abort the transfer. A passive receiver flag excludes that receiver from delivery. |
| `CAN_SIG_OVERLOAD_FRAME` | `CanPhy` → `CanBus` → `CanPhy` → `CanMac` | `activeErrorFlag`, `nominalBitrate` | Accepted by `CanBus` during `IFS` (up to 2 consecutive) or overlaid on an existing overload flag. This sets `busBusy = true` in `CanMac` without altering TEC/REC. |
| `CAN_SIG_BUS_IDLE` | `CanBus` → `CanPhy` → `CanMac` | `nominalBitrate` | Broadcast at end of IFS (or when last active winner withdraws). It clears `busBusy` and triggers `tryStartArbitration()`. |
| `CAN_SIG_WITHDRAW` | `CanMac` → `CanPhy` → `CanBus` | Port | Stops participation on stop or crash. The bus drops pending bids from that port and aborts a frame if its last sender withdraws. |
| `CAN_SIG_REJOIN` | `CanMac` → `CanPhy` → `CanBus` | Port | Restores participation on operational start, subject to the controller's current mode and error state. |
| `CAN_SIG_BUS_BUSY` | `CanBus` → `CanPhy` → `CanMac` | Bus state | Prevents a new bid until the bus is idle. |
| `CAN_SIG_RECESSIVE_SEQ` | `CanBus` → `CanPhy` → `CanMac` | `recessiveOccurrences`, `busBusy` | Reports one or more runs of eleven recessive bits for bus-off recovery. |
| `CAN_SIG_DOMINANT_AFTER_FLAG` | `CanBus` → `CanPhy` → `CanMac` | Observation after an error flag | A participating receiver with error signalling enabled adds eight to REC. |

### 4.3 Protocol registration, PCAP capture, and signals

`CanProtocol.cc` self-registers `inet::can::protocol` at static initialization. At `INITSTAGE_LINK_LAYER`, `CanMac` calls `registerService(can::protocol, gate(upperLayerInGateId), gate(upperLayerOutGateId))` so `li` knows which interface serves `can::protocol`. At `INITSTAGE_APPLICATION_LAYER`, each `CanApp` with `receiveEnabled` calls `registerProtocol` for either `isotp::protocol` or `can::protocol` on `socketOut`/`socketIn`.

For packet captures, `PcapRecorder` listens to `packetSentToLower` at
arbitration win and `packetReceivedFromLower` before local filtering.
`CanSocketCanPcapRecorderHelper` converts those packets to SocketCAN
records. A frame in the receiver's capture can be absent from the
application's statistics if the acceptance filter rejected it.

A successful transmission or internal loopback also emits
`canTransmissionConfirmed`. `IsoTp` matches the packet tree ID to its
pending frame. This tells the transport layer when to start a timeout
or the minimum separation interval between two Consecutive Frames.

## 5. Services offered and used

| Part | Offers | Uses |
| --- | --- | --- |
| `CanNode` | `INetworkNode` (via `NodeBase`) | `IApp`, `IProtocolLayer` (optional `isotp`), `ICanInterface`, `IInterfaceTable`, `PcapRecorder` |
| `CanApp` | `IApp` (NED), `ILifecycle` (via `ApplicationBase`) | `IInterfaceTable`, `IProtocolRegistrationListener`, `CanBitTiming`, `CanReq`/`CanInd`, `IsoTpReq` |
| `CanInterface` | `ICanInterface` / `INetworkInterface` (NED) | `IInterfaceTable`, `ITrafficConditioner` (optional), `IPacketQueue`, `ICanMac`, `ICanPhy` |
| `CanMac` | `ICanMac` (NED), `IMacProtocol`, `IActivePacketSink`, `ILifecycle` (via `MacProtocolBase`) | `IPassivePacketSource` (`txQueue`), `IProtocolRegistrationListener`, `NetworkInterface`, `CanBitTiming`, `CanAcceptanceFilter`, `CanSignal` |
| `CanPhy` | `ICanPhy` (NED) | `CanBitTiming`, `CanSignal` |
| `CanBus` | `ICanBus` (NED) | `CanBitTiming`, `CanSignal` |
| `CanIdPacketComparator` | Registered packet comparator function | `CanBitTiming`, `CanReq`, `CanFrameHeader` |
| `CanFrameHeaderSerializer` | Registered `FieldsChunkSerializer` for `CanFrameHeader` | `CanBitTiming`, `CanFrameHeader` |
| `CanProtocolDissector` / `CanProtocolPrinter` | Registered dissector / printer for `can::protocol` | `CanFrameHeader`, `can::protocol` |
| `CanSocketCanPcapRecorderHelper` | `PcapRecorder::IHelper` | `CanFrameHeader`, `can::protocol` |

## 6. Initialization

INET initializes each layer in stages. This makes the interface and its
registered service available before the application sends traffic.

| Stage | What to check |
|---|---|
| `INITSTAGE_LOCAL` | `CanApp` creates its send timer. `CanMac` locates its queue and creates its suspension and receive-drain timers. `CanPhy` configures faults and timing. `CanBus` prepares per-port state and timers. |
| `INITSTAGE_NETWORK_INTERFACE_CONFIGURATION` | The interface registers with the node. The MAC sets the data rate, a 2,048-byte maximum transmission unit and the broadcast and multicast flags. |
| `INITSTAGE_LINK_LAYER` | The MAC registers the CAN service and reports the port configuration. An operational controller attached to the bus requests to join. |
| `INITSTAGE_APPLICATION_LAYER` | `CanApp` looks up the interface, registers its receive protocol if needed and schedules traffic when enabled. |

The PHY can send a port configuration during initialization for a local
fault schedule or a timing check. OMNeT++ queues that message for
simulation time zero. By the time the bus processes it, its per-port
arrays have been initialized.

## 7. Lifecycle operations

A start, stop or crash is a node operation. A bus-off transition is an
error state of a running controller. The difference matters when
diagnosing why a controller has fallen silent.

| Module | Start | Stop or crash |
|---|---|---|
| `CanInterface` | Brings the network interface up. | Brings the interface down. |
| `CanMac` | Sends `CAN_SIG_REJOIN` and the port configuration. If already bus-off, requests recovery and starts the count again. | Cancels `suspendTimer` and `rxDrainTimer`, clears receive and attempt state, withdraws the port and discards the current transmit frame. |
| `CanApp` | Schedules a release on the local clock if the send count and time window permit it, including any release jitter. | Cancels the send timer and pending remote replies. |
| `CanPhy` and `CanBus` | Process the MAC's port messages. | The bus removes the withdrawn port from contention and acknowledgements. Neither module directly implements `ILifecycle`. |

The transmit queue is separate from the MAC's current frame. The MAC
does not flush the queue when it discards that frame.

## 8. Core flows

### 8.1 Contended CSMA/CR arbitration and delivery

Nodes A and B have Classical base frames ready at the same time. Both
bids enter `arbitrationWindow`. The first differing identifier bit is
dominant for A (`0x100`) and recessive for B (`0x200`), so A wins.
B waits for the bus to become idle and can receive A's frame in the
meantime. After the three-bit intermission (6 µs at 500 kbit/s), B can
bid again. With default reselection, it competes with the highest
priority packet then in its queue.

```mermaid
sequenceDiagram
    participant AppA as CanApp (Node A, ID 0x100)
    participant MacA as CanMac (Node A)
    participant PhyA as CanPhy (Node A)
    participant Bus as CanBus
    participant PhyB as CanPhy (Node B)
    participant MacB as CanMac (Node B, ID 0x200)

    AppA->>MacA: Packet + CanReq(0x100) via queue
    MacA->>PhyA: CAN_SIG_ARB_BID (encapsulated frame)
    PhyA->>Bus: CAN_SIG_ARB_BID (+ duration, IFS)
    Note over Bus: Phase: IDLE -> ARBITRATION (arm arbTimer)
    MacB->>PhyB: CAN_SIG_ARB_BID (ID 0x200)
    PhyB->>Bus: CAN_SIG_ARB_BID (+ duration, IFS)
    Note over Bus: arbTimer fires -> resolveArbitration() (0x100 < 0x200)
    Bus->>PhyB: CAN_SIG_ARB_LOST
    PhyB->>MacB: CAN_SIG_ARB_LOST (state -> WAITING_BUS_IDLE)
    Bus->>PhyA: CAN_SIG_ARB_WON
    PhyA->>MacA: CAN_SIG_ARB_WON (state -> TRANSMITTING, emit packetSentToLower)
    Note over Bus: Phase: DATA (wait frameDuration - ifsDuration - arbitrationWindow)
    Bus->>PhyB: CAN_SIG_DATA_FRAME (delivered to active peers)
    PhyB->>MacB: CAN_SIG_DATA_FRAME (onRxSuccess, filter, sendUp with CanInd)
    Bus->>PhyA: CAN_SIG_TX_ACKED
    PhyA->>MacA: CAN_SIG_TX_ACKED (delete currentTxFrame, onTxSuccess)
    Note over Bus: Phase: IFS (3 nominal bit times)
    Bus->>PhyA: CAN_SIG_BUS_IDLE
    Bus->>PhyB: CAN_SIG_BUS_IDLE
    PhyB->>MacB: CAN_SIG_BUS_IDLE -> tryStartArbitration() retries ID 0x200
```

If two bids tie in arbitration, `CanBus` compares the encoded frames.
Matching frames can proceed together, subject to acknowledgement from
an eligible receiver. For differing frames the bus calculates when the
first differing bit reaches the wire and schedules the error at that
offset. The senders transmitting a recessive bit detect the mismatch.

### 8.2 Error detection, error confinement, and Bus-Off recovery

**Repeated active errors.** A scheduled receive fault makes the PHY report
`CAN_SIG_RX_ERROR_IND`. The receiving MAC updates REC and, if error active,
signals the error with a dominant flag. This aborts the transmission.
Overlapping error flags can extend the dominant interval from six to
twelve bits. The delimiter adds another eight bits.

For a series of failures that each add eight to TEC, starting at zero,
the sender reaches 128 after 16 and **256 after 32**. At 128 it becomes
error passive. At 256 it goes bus-off, drops the current frame and
reports the state to the bus. With the default `automaticBusOffRestart`,
the controller requests recovery immediately. It counts 128 sequences
of eleven consecutive recessive bits, clears TEC and REC, then resumes
normal operation when the bus permits it. The
[error confinement showcase](../../../showcases/can/errorconfinement/doc/index.rst)
uses injected transmit errors to cross the same thresholds.

**No acknowledgement.** A lone transmitter has no eligible receiver to
acknowledge a frame. Once it becomes error passive, an acknowledgement
error leaves TEC unchanged if the sender sees no dominant bit during its
passive error flag. This exception explains why repeated missing
acknowledgements alone can leave a node at TEC 128.

```mermaid
sequenceDiagram
    participant MacTx as CanMac (Transmitter)
    participant PhyTx as CanPhy (Transmitter)
    participant Bus as CanBus
    participant PhyRx as CanPhy (Receiver w/ rxErrorFrameSchedule)
    participant MacRx as CanMac (Receiver)

    Note over Bus: resolveArbitration() enters DATA
    Bus->>PhyRx: CAN_SIG_FRAME_START
    PhyRx->>MacRx: CAN_SIG_RX_ERROR_IND (CAN_ERR_BIT)
    Note over MacRx: onRxError() (REC += 1), localRxErrorReported = true
    MacRx->>PhyRx: CAN_SIG_ERROR_FRAME (activeErrorFlag = true)
    PhyRx->>Bus: CAN_SIG_ERROR_FRAME
    Note over Bus: Abort DATA -> ERROR_OVERLOAD (6 dom + 8 del bits)
    Bus->>PhyTx: CAN_SIG_ERROR_FRAME (isErrorDetector = false)
    Bus->>PhyRx: CAN_SIG_ERROR_FRAME (isErrorDetector = true)
    PhyTx->>MacTx: CAN_SIG_ERROR_FRAME -> onTxError (TEC += 8)
    PhyRx->>MacRx: CAN_SIG_ERROR_FRAME (clears localRxErrorReported, no double REC)
    alt TEC > 255 (CAN_BUS_OFF)
        MacTx->>PhyTx: CAN_SIG_PORT_CONFIG (errorState = CAN_BUS_OFF)
        PhyTx->>Bus: CAN_SIG_PORT_CONFIG (portErrorState[tx] = CAN_BUS_OFF)
        Note over MacTx: Drop currentTxFrame, count 128 x 11 recessive bits
        Bus->>PhyTx: CAN_SIG_RECESSIVE_SEQ (128 sequences in total)
        PhyTx->>MacTx: CAN_SIG_RECESSIVE_SEQ -> TEC=0, REC=0, ERROR_ACTIVE
        MacTx->>PhyTx: CAN_SIG_PORT_CONFIG (errorState = CAN_ERROR_ACTIVE)
        PhyTx->>Bus: CAN_SIG_PORT_CONFIG
    end
```

When a receiver is error passive, it sends `activeErrorFlag = false`.
The bus adds that port to `erroredRxPorts` and continues the data
phase. Other eligible receivers can still accept and acknowledge the frame.

### 8.3 Remote frame auto-reply and optional ISO-TP path

With `receiveEnabled` and `autoReplyRtr` enabled, `CanApp` answers a
Classical remote request matching its `canId`. The data frame uses
the requested format and length. A positive `rtrReplyDelay` defers
the response. Otherwise the application submits it immediately.

To send a diagnostic message, set the node's `isotp.typename` to
`"IsoTp"` and enable `useIsoTp` on the application. This changes the
application's dispatch protocol to ISO-TP. The MAC still sends and
receives ordinary CAN frames. Compare the
[polling](../../../showcases/can/rtroneshot/doc/index.rst) and
[diagnostic](../../../showcases/can/isotp/doc/index.rst) captures.

## 9. Points to check

Keep the following limits in mind when interpreting a trace.

1. **Unused `CanErrorInd` tag.** `CanTag.msg` defines `CanErrorInd`, but `CanMac` currently exposes controller error state and counters through `canErrorStateChanged`, `canTecChanged`, and `canRecChanged` signals rather than attaching `CanErrorInd` to packets.
2. **No `ILifecycle` on `CanPhy` or `CanBus`.** Both extend `SimpleModule` directly. Bus withdrawal/rejoin is driven by `CanMac`, so `CanPhy::overloadBurstTimer` is not cancelled if a node stops or crashes mid-burst.
3. **Frame-event physical model.** The bus validates the represented frame bits for receivers on a common bus. Detailed per-node waveforms, sampling and transceiver mode switching are outside the current model.
4. **Host representation of CRCs.** The PHY supplies the encoded CRC bits to the bus in the signal. The packet header used for SocketCAN capture retains its host representation.
