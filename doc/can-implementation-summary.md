# RODAS CAN Implementation Summary

In the arbitration showcase, the powertrain controller loses a contest for the
bus every 2 ms. Each loss costs it 226 µs. Its error counter stays put.
Yielding to a brake frame is part of normal operation.

A Controller Area Network (CAN) lets several computers in a vehicle share one
bus. Each computer, or electronic control unit (ECU), can broadcast a frame.
The identifier helps decide which sender goes first and which messages
receivers accept.

Start with [the example network](../examples/can/CanBusExample.ned) to
follow one packet. The [seven showcases](../showcases/can/index.rst)
measure contention, faults, mixed traffic, filtering, transmission time,
diagnostic transfers and polling. The diagrams below connect those
measurements to the modules that produce them.

## 1. At a Glance

RODAS simulates CAN at frame boundaries and other significant events.
`CanBus` collects requests to transmit, called **bids**, and compares the
arbitration bits in the order they would appear on the wire. At the first
difference, a dominant zero wins over a recessive one. A sender that loses
can bid again. If senders tie and their later bits disagree, the bus
models a collision. `CanPhy` calculates how long the frame occupies the
bus, including any extra bits inserted by the configured stuffing model.

The [ISO 11898-1:2024](https://www.iso.org/standard/86384.html) frame
formats below use the rates from the examples. The nominal rate applies
during arbitration. CAN FD (Flexible Data-Rate) can switch rates for the
data phase using the bit rate switch (BRS). CAN XL allows larger payloads.

| Frame family | Base / extended format | Maximum payload | Example nominal / data rate | What changes |
|---|---|---:|---|---|
| Classical CAN | `CBFF` (11 bits) / `CEFF` (29 bits) | 8 B | 500 / 500 kbit/s | A remote frame can request data from another node. |
| CAN FD | `FBFF` (11 bits) / `FEFF` (29 bits) | 64 B | 500 kbit/s / 2 Mbit/s | A larger frame can carry more data. The error state indicator (ESI) reports whether the sender is error passive. |
| CAN XL | 11-bit priority identifier | 2,048 B | 500 kbit/s / 10 Mbit/s | A virtual channel identifier (VCID), service data unit type (SDT) and acceptance field (AF) describe the traffic. |

ISO-TP (ISO 15765-2) is a transport protocol above CAN. It splits a long
application message into frames and reassembles them at the receiver.
For example, the diagnostic showcase transfers 256 bytes using either
Classical CAN or CAN FD. The RODAS `IsoTp` module also accepts XL and
defaults to a 65,535-byte receive buffer (`rxMaxBufferSize`).

### Source Tree Map

| Subsystem | Location | Key Modules / Classes |
| :--- | :--- | :--- |
| **ECU Node** | `src/rodas/node/can/` | `CanNode` |
| **Application** | `src/rodas/applications/canapp/` | `CanApp` |
| **Transport (ISO-TP)** | `src/rodas/transportlayer/isotp/` and `src/rodas/transportlayer/contract/isotp/` | `IsoTp`, `IsoTpHeader`, `IsoTpReq`/`IsoTpInd`, `IsoTpHeaderSerializer`, `IsoTpProtocolDissector` |
| **Link Layer & MAC** | `src/rodas/linklayer/can/` | `CanInterface`, `CanMac`, `CanAcceptanceFilter`, `CanBitTiming`, `CanIdPacketComparator`, `CanLatestValueQueue`, `CanFrameHeader`, `CanReq`/`CanInd`, `CanSocketCanPcapRecorderHelper` |
| **Physical Layer & Bus** | `src/rodas/physicallayer/wired/can/` | `CanPhy`, `CanBus`, `CanSignal` |
| **Examples & Showcases** | `examples/can/`, `showcases/can/` | `CanBusExample` (5 configs) and 7 showcases |
| **Verification Tests** | `tests/protocol/can/`, `tests/module/can_*.test` | ISO 11898-1:2024 protocol suites, lifecycle, and SocketCAN PCAP tests |

---

## 2. System Architecture

Follow the arrows from `CanApp` through the dispatchers. A short message
can go straight to the CAN interface. A diagnostic transfer can go through
`IsoTp` first. The interface queue orders waiting packets. The medium access
control module (`CanMac`) selects the next packet, builds a frame and
asks the physical layer (`CanPhy`) to bid for the shared bus. With the
default `reselectOnRetry = true`, the MAC
bids using a copy and pulls the original packet from the queue when it wins.

The modules exchange INET packets with metadata tags above the MAC and
`CanSignal` messages below it. Statistics recorders observe events such
as `canArbitrationLost`. The optional `PcapRecorder` captures the selected
frames for later inspection.

### 2.1 Node, Interface, and Shared Bus Topology

```mermaid
flowchart TD
    subgraph Node["CanNode (extends NodeBase)"]
        IFT["interfaceTable: InterfaceTable"]
        PCAP["pcapRecorder[]: PcapRecorder (optional)"]
        APP["app[]: IApp (default CanApp)"]
        AT["at: MessageDispatcher"]
        ISOTP["isotp: IProtocolLayer (optional IsoTp)"]
        LI["li: MessageDispatcher"]

        subgraph NIC["can[i]: CanInterface (extends NetworkInterface)"]
            ETC["egressTC: ITrafficConditioner (optional)"]
            ITC["ingressTC: ITrafficConditioner (optional)"]
            Q["queue: IPacketQueue (CanIdPacketComparator / CanLatestValueQueue)"]
            MAC["mac: CanMac (owns CanAcceptanceFilter)"]
            PHY["phy: CanPhy"]
        end

        APP <-->|"Packet + CanReq/CanInd or IsoTpReq/IsoTpInd"| AT
        AT <-->|"direct CAN"| LI
        AT <-->|"if isotp configured"| ISOTP
        ISOTP <-->|"Packet + CanReq/CanInd"| LI
        LI -->|"upperLayerIn"| ETC
        ETC --> Q
        LI -->|"if no egressTC"| Q
        Q -->|"pull (IActivePacketSink)"| MAC
        MAC -->|"upperLayerOut"| ITC
        ITC --> LI
        MAC -->|"if no ingressTC"| LI
        MAC <-->|"CanSignal"| PHY
    end

    BUS["CanBus (shared wired-AND medium)"]
    PEERS["Other CanNode ECUs"]

    PHY <-->|"phys <-> cang[i] <-> port[k] (CanSignal)"| BUS
    BUS <-->|"port[j] (CanSignal)"| PEERS
    MAC -.->|"packetSentToLower / packetReceivedFromLower"| PCAP
```

### 2.2 State Ownership Boundaries

If a frame waits in the queue, start with the controller. If several
controllers bid at once, look at the bus. Each module records its own
decisions and counters.

| State Category | Purpose | Owner(s) |
| :--- | :--- | :--- |
| **Catalog (immutable)** | Data length code (DLC) tables, arbitration bits in transmission order, CRC polynomials (`CRC-15`/`17`/`21`, `PCRC-13`, `FCRC-32`), stuffing rules, protocol IDs | `CanBitTiming`, `can::protocol`, `isotp::protocol` |
| **Configuration (init-time)** | Bitrates, `stuffingMode`, `acceptanceFilter`, `oneShotMode`, `controllerCapability`, `arbitrationWindow`, fault/overload schedules | `CanInterface`, `CanMac`, `CanAcceptanceFilter`, `CanPhy`, `CanBus`, `IsoTp` |
| **Control (decisions)** | Queue order, bids, retries, bus isolation and rejoining, fault and overload injection | `PacketQueue` + `CanIdPacketComparator`, `CanMac`, `CanPhy` |
| **Status (runtime)** | `MacTxState`, `busBusy`, `TEC`/`REC`/`errorState`, `inSuspendTransmission`, `BusPhase`, `portActive`, `pendingBids`, `activeFrame` | `CanMac`, `CanBus`, `CanPhy` |

### 2.3 Protocol Extension Without Core Edits

RODAS uses INET registries to add CAN protocol and packet handling.

- `can::protocol` and `isotp::protocol` self-register in `inet::Protocol`.
- `CanIdPacketComparator` registers `compareCanPackets` so `PacketQueue` dequeues strictly in on-wire arbitration order.
- `CanFrameHeaderSerializer` registers in `ChunkSerializerRegistry` for SocketCAN capture encoding.
- `CanProtocolDissector` and `CanProtocolPrinter` power packet inspection in Cmdenv logs and Qtenv.
- `CanSocketCanPcapRecorderHelper` converts captured frames into standard Linux SocketCAN PCAP records (`16 B` Classical CAN, `72 B` CAN FD, `12 + L B` CAN XL) readable directly by Wireshark and `tshark`.

---

## 3. Class Diagram & Protocol Artifacts

### 3.1 Active Modules and Helpers

Start with `CanMac` in the diagram. It owns the receive filter and pulls
outgoing packets from a queue. The controller and the shared bus use the
same `CanBitTiming` helper to compare priorities.

```mermaid
classDiagram
    class ApplicationBase
    class MacProtocolBase
    class SimpleModule
    class PacketQueue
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
        -simtime_t deadline
        +handleMessageWhenUp(msg)
        #sendCanFrame(overrideRtr, rtrVal, overrideLen, overrideDlc, overrideFormat)
    }

    class IsoTp {
        -CanFrameFormat frameFormat
        -uint32_t txCanId
        -uint32_t rxCanId
        -int txDl
        -int blockSize
        -int stMin
        +handleMessage(msg)
    }

    class CanLatestValueQueue {
        +pushPacket(packet, gate)
    }

    class CanMac {
        -MacTxState txState
        -bool busBusy
        -int tec
        -int rec
        -CanErrorState errorState
        -int retransmissionLimit
        -int busOffRecessiveSeqCount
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
    SimpleModule <|-- IsoTp
    PacketQueue <|-- CanLatestValueQueue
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

### 3.2 Headers, Tags, Signals, and Packet Tooling

`CanReq` records what the sender wants to transmit. `CanFrameHeader`
describes the resulting frame. `CanInd` tells the recipient what arrived.
The capture helper converts frames to the SocketCAN representation,
including any padding required by that format.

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

    class CanFrameHeaderSerializer
    class CanProtocolDissector
    class CanProtocolPrinter
    class CanSocketCanPcapRecorderHelper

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

### 3.3 Key Algorithmic Details

**Arbitration.** The queue comparator and `CanBus::resolveArbitration`
both use `CanBitTiming::compareArbitrationPriority`. With a shared 11-bit
prefix of `0x100`, the model compares format and request bits as well.
The following list goes from highest to lowest priority.

1. Classical base data frame (`CBFF`)
2. FD base data frame (`FBFF`)
3. XL frame
4. Classical base remote request
5. Extended frames with the same base prefix

**Acceptance.** `CanAcceptanceFilter` accepts a frame if any configured
rule matches. Use `id/mask` or include XL fields with
`id/mask@vcid/vcidMask:af/afMask`. Each mask selects the bits to compare,
so `0x110/0x7ff` checks all 11 base identifier bits. Separate rules with
a comma or semicolon. An empty filter accepts all frames.

**Queued updates.** `CanLatestValueQueue` replaces a waiting frame when a
new one has the same arbitration key. For example, an unsent speed
measurement can give way to a newer reading. A frame already in the MAC
is outside this queue.

---

## 4. Runtime Interactions & State Machines

### 4.1 Packet Transformation Pipeline

The direct CAN path below uses TX for transmission and RX for reception.
The interframe space (IFS) separates successive frames.

```mermaid
flowchart LR
    A["CanApp (TX): BytesChunk + CanReq + DispatchProtocolReq + InterfaceReq"]
    Q["PacketQueue: ordered by CanIdPacketComparator"]
    M1["CanMac (TX): strips CanReq, prepends CanFrameHeader, sets PacketProtocolTag"]
    P1["CanPhy (TX): wraps Packet in CanSignal (ARB_BID + frameDuration + IFS)"]
    B["CanBus: arbitrates, checks ACK, broadcasts DATA_FRAME"]
    M2["CanMac (RX): filters, pops CanFrameHeader, attaches CanInd + InterfaceInd"]
    A2["CanApp (RX): reads BytesChunk + CanInd"]

    A --> Q --> M1 --> P1 --> B --> M2 --> A2
```

### 4.2 Contention, arbitration and delivery

Node A and node B both see an idle bus and bid within `arbitrationWindow`.
Their base identifiers are `0x100` and `0x200`. At the first differing bit
A sends zero, so it wins. B listens to the winning frame and can acknowledge
it. After the three-bit intermission B can compete again. Losing arbitration
does not count as a transmission error.

```mermaid
sequenceDiagram
    participant AppA as CanApp (Node A, 0x100)
    participant MacA as CanMac (Node A)
    participant PhyA as CanPhy (Node A)
    participant Bus as CanBus
    participant PhyB as CanPhy (Node B)
    participant MacB as CanMac (Node B, 0x200)

    AppA->>MacA: Packet + CanReq(0x100) via queue
    MacA->>PhyA: CAN_SIG_ARB_BID (encapsulated frame)
    PhyA->>Bus: CAN_SIG_ARB_BID (+ duration, IFS)
    Note over Bus: Phase: IDLE -> ARBITRATION (arm arbTimer)
    MacB->>PhyB: CAN_SIG_ARB_BID (0x200)
    PhyB->>Bus: CAN_SIG_ARB_BID (+ duration, IFS)
    Note over Bus: arbTimer fires -> resolveArbitration() (0x100 wins)
    Bus->>PhyB: CAN_SIG_ARB_LOST
    PhyB->>MacB: CAN_SIG_ARB_LOST (state -> WAITING_BUS_IDLE)
    Bus->>PhyA: CAN_SIG_ARB_WON
    PhyA->>MacA: CAN_SIG_ARB_WON (state -> TRANSMITTING, emit packetSentToLower)
    Note over Bus: Phase: DATA (frameDuration - ifsDuration - arbitrationWindow)
    Bus->>PhyB: CAN_SIG_DATA_FRAME (to active peers)
    PhyB->>MacB: CAN_SIG_DATA_FRAME (onRxSuccess, filter, sendUp + CanInd)
    Bus->>PhyA: CAN_SIG_TX_ACKED
    PhyA->>MacA: CAN_SIG_TX_ACKED (delete currentTxFrame, onTxSuccess)
    Note over Bus: Phase: IFS (3 nominal bit times)
    Bus->>PhyA: CAN_SIG_BUS_IDLE
    Bus->>PhyB: CAN_SIG_BUS_IDLE
    PhyB->>MacB: CAN_SIG_BUS_IDLE -> tryStartArbitration() retries 0x200
```

### 4.3 Error Detection, Confinement, and Bus-Off Recovery

Each controller keeps transmit and receive error counters (TEC and REC).
In the error injection shown below, TEC rises by eight on the sender and
REC by one on the detecting receiver. Other errors have different counting
rules. If either counter reaches 128, the controller becomes **error
passive**. It limits how it reports errors and can incur an extra eight-bit
wait before sending again. If TEC exceeds 255, the controller goes
**bus-off** and stops participating. With automatic recovery enabled, it rejoins after
observing 128 sequences of 11 consecutive recessive bits.

```mermaid
sequenceDiagram
    participant MacTx as CanMac (Transmitter)
    participant PhyTx as CanPhy (Transmitter)
    participant Bus as CanBus
    participant PhyRx as CanPhy (Receiver w/ fault schedule)
    participant MacRx as CanMac (Receiver)

    Note over Bus: resolveArbitration() enters DATA
    Bus->>PhyRx: CAN_SIG_FRAME_START
    PhyRx->>MacRx: CAN_SIG_RX_ERROR_IND (CAN_ERR_BIT)
    Note over MacRx: onRxError() (REC += 1)
    MacRx->>PhyRx: CAN_SIG_ERROR_FRAME (activeErrorFlag = true)
    PhyRx->>Bus: CAN_SIG_ERROR_FRAME
    Note over Bus: Abort DATA -> ERROR_OVERLOAD (6 dom + 8 del bits)
    Bus->>PhyTx: CAN_SIG_ERROR_FRAME (isErrorDetector = false)
    Bus->>PhyRx: CAN_SIG_ERROR_FRAME (isErrorDetector = true)
    PhyTx->>MacTx: CAN_SIG_ERROR_FRAME -> onTxError() (TEC += 8)
    PhyRx->>MacRx: CAN_SIG_ERROR_FRAME (no double REC)
    alt TEC > 255 (CAN_BUS_OFF)
        MacTx->>PhyTx: CAN_SIG_PORT_CONFIG (CAN_BUS_OFF)
        PhyTx->>Bus: CAN_SIG_PORT_CONFIG (isolate port)
        Note over MacTx: Drop currentTxFrame, wait for 128 x 11 recessive bits
        Bus->>PhyTx: CAN_SIG_RECESSIVE_SEQ (128 sequences in total)
        PhyTx->>MacTx: CAN_SIG_RECESSIVE_SEQ -> TEC=0, REC=0, ERROR_ACTIVE
        MacTx->>PhyTx: CAN_SIG_PORT_CONFIG (CAN_ERROR_ACTIVE)
        PhyTx->>Bus: CAN_SIG_PORT_CONFIG (rejoin bus)
    end
```

### 4.4 Controller and Bus State Machines

Read the three diagrams as concurrent decisions. A controller can wait for
the bus while its own error state stays unchanged and the bus finishes
another controller's frame.

```mermaid
stateDiagram-v2
    state "CanMac TX State" as TxSM {
        [*] --> IDLE
        IDLE --> BIDDING: tryStartArbitration() sends ARB_BID
        BIDDING --> TRANSMITTING: ARB_WON
        BIDDING --> WAITING_BUS_IDLE: ARB_LOST or ARB_DEFERRED
        BIDDING --> IDLE: BUS_OFF
        TRANSMITTING --> IDLE: TX_ACKED or BUS_OFF
        TRANSMITTING --> WAITING_BUS_IDLE: ACK_ERROR or ERROR_FRAME (retry)
        TRANSMITTING --> IDLE: transmission retry limit reached
        WAITING_BUS_IDLE --> IDLE: BUS_IDLE (retry)
    }

    state "CanMac Error Confinement" as ErrSM {
        [*] --> CAN_ERROR_ACTIVE
        CAN_ERROR_ACTIVE --> CAN_ERROR_PASSIVE: TEC >= 128 or REC >= 128
        CAN_ERROR_PASSIVE --> CAN_ERROR_ACTIVE: TEC < 128 and REC < 128
        CAN_ERROR_PASSIVE --> CAN_BUS_OFF: TEC > 255 (report bus-off via PORT_CONFIG)
        CAN_BUS_OFF --> CAN_ERROR_ACTIVE: 128 x 11 recessive bits (TEC=0, REC=0)
    }

    state "CanBus Medium Phase" as BusSM {
        [*] --> BUS_IDLE
        BUS_IDLE --> ARBITRATION: first ARB_BID
        ARBITRATION --> DATA: winner selected
        ARBITRATION --> ERROR_OVERLOAD: external ERROR_FRAME
        DATA --> IFS: frameEndTimer (ACK peers > 0)
        DATA --> ERROR_OVERLOAD: ACK_ERROR / collision / active ERROR_FRAME
        ERROR_OVERLOAD --> IFS: errorEndTimer (14..20 bits)
        IFS --> ERROR_OVERLOAD: OVERLOAD_FRAME (count < 2)
        IFS --> BUS_IDLE: ifsTimer (3 bits, broadcast BUS_IDLE)
    }
```

### 4.5 Initialization and Lifecycle

At startup, each module reads its parameters. The interface registers with
the interface table, the MAC registers the CAN protocol and joins the bus,
and the application resolves its interface before scheduling traffic.

A stop or crash causes `CanMac` to send `CAN_SIG_WITHDRAW`. The bus no
longer counts acknowledgements from that port. If the sole transmitter
crashes during a frame, the bus aborts that transmission. A later startup
lets the MAC rejoin the bus.

---

## 5. Examples (`examples/can/`)

The [example network](../examples/can/CanBusExample.ned) connects the
powertrain, body and diagnostic controllers to one bus. After
[building RODAS](../README.md#build-on-linux), run the following commands
from the repository root. Replace `Cmdenv` with `Qtenv` to watch a run.

```bash
source setenv
cd examples/can
for config in ClassicalCanArbitration CanFdMixedRate CanXlHighPayload \
              ErrorConfinementAndBusOff IsoTpDiagnostics
do
    rodas --release -u Cmdenv -c "$config" -r 0
done
```

All [five configurations](../examples/can/omnetpp.ini) ran for 100 ms with
seed set 0. Read `packetReceived:count` at each application and
`canArbitrationLost:count` on its MAC.

| Configuration | What happens | What to look for |
|---|---|---|
| `ClassicalCanArbitration` | All three senders start at 1 ms and repeat every 10 ms. | Powertrain, body and diagnostic controllers lose 0, 10 and 20 bids respectively. Each still receives 20 frames from the other two. |
| `CanFdMixedRate` | The powertrain controller sends 64 bytes every 5 ms, switching from 500 kbit/s to 2 Mbit/s for data. | Each other application receives 20 frames. |
| `CanXlHighPayload` | The same sender releases 2,048 bytes every 10 ms with a 10 Mbit/s data phase. | Each other application receives ten frames. Inspect VCID `0x2a`, SDT `0x03` and AF `0x11223344`. |
| `ErrorConfinementAndBusOff` | The first 32 transmit attempts fail. The powertrain controller goes bus-off and recovers. | The diagnostic controller receives ten frames from the body controller. The failed powertrain frame is discarded. |
| `IsoTpDiagnostics` | The diagnostic application transfers 512 bytes over CAN FD. | The powertrain application receives one message. The body controller observes eleven frames in `results/isotp_diag.pcap`, including flow control. |

## 6. Showcases, Qtenv Captures & Performance Results

The [seven showcases](../showcases/can/index.rst) use separate networks.
The measurements below are from release run 0, seed set 0, on OMNeT++
6.5.0 and INET 4.8.0. The Qtenv captures illustrate the topologies.
Follow the linked studies to reproduce the measurements in Cmdenv.

### 6.1 Priority Arbitration & Frame Format Scaling (`showcases/can/arbitration`)

In the [arbitration study](../showcases/can/arbitration/doc/index.rst),
four controllers send while a fifth listens. `CanBus` decides each contest,
and `CanMac` records each lost bid. Follow the powertrain traffic. Every
2 ms it loses once to a brake frame and waits 226 µs.

![CanArbitrationShowcase Qtenv topology](../showcases/can/arbitration/doc/media/topology.png)

#### Contention (`PriorityArbitration`, 0.2 s run at 500 kbps)

| ECU | CAN ID | Period | Frames Sent | Arbitration Losses | Mean / Max Queueing Delay |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `brakeEcu` | `0x080` | 2.0 ms | 100 | 0 | 0 µs / 0 µs |
| `powertrainEcu` | `0x100` | 2.0 ms | 100 | 100 | 226 µs / 226 µs |
| `bodyEcu` | `0x200` | 1.0 ms | 199 | 200 | 292 µs / 452 µs |
| `telemetryEcu` | `0x300` | 0.5 ms | 398 | 399 | 381 µs / 678 µs |

The MACs started 797 transmissions. The monitor recorded 796 completed
frames before 200 ms. The last transmission crossed the time limit. Each
lost bid adds waiting time. The frame can compete again.

![Priority arbitration counts and queueing delays](../showcases/can/arbitration/doc/media/arbitration_priority.png)

#### Payload Goodput Scaling Across CAN Generations

Divide the useful payload bits received at the monitor by the 199 ms
from the first release to the time limit. This gives **goodput**. The
31.8-fold gain compares specific workloads. Frame size, data rate and
send interval all change while arbitration stays at 500 kbit/s.

| Configuration | Format & Data Rate | Payload | Frames Received | Achieved Goodput | Speedup |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `FormatClassical` | `CBFF` @ 500 kbps | 8 B | 796 | 256 kbps | 1.0× |
| `FormatCanFdNoBrs` | `FBFF` @ 500 kbps (`BRS=0`) | 64 B | 159 | 409 kbps | 1.6× |
| `FormatCanFdBrs` | `FBFF` @ 500k / 2 Mbps (`BRS=1`) | 64 B | 497 | 1.28 Mbps | 5.0× |
| `FormatCanXl` | `CAN XL` @ 500k / 10 Mbps | 2048 B | 99 | 8.15 Mbps | **31.8×** |

![Payload goodput scaling across Classical CAN, CAN FD, and CAN XL](../showcases/can/arbitration/doc/media/format_throughput.png)

---

### 6.2 Error Confinement & Bus-Off Recovery (`showcases/can/errorconfinement`)

The [fault study](../showcases/can/errorconfinement/doc/index.rst)
uses `CanPhy` to inject errors. Follow the sender's TEC and the observer's
REC alongside the error state on each `CanMac`.

![CanErrorConfinementShowcase Qtenv topology](../showcases/can/errorconfinement/doc/media/topology.png)

* In `BusOffIsolationAndRecovery`, 32 errors drive the sender to TEC 256
  at 6.458 ms. Recovery at 9.498 ms follows **3.040 ms** of isolation.
  The healthy controller also uses the bus, so counting the required idle
  sequences takes longer than the 2.816 ms possible on a quiet bus. The
  observer receives 28 valid frames, including all 15 from the healthy node.
* In `ErrorPassiveRecovery`, 16 errors raise TEC to 128 and REC to 16.
  The next successful transmission reduces TEC to 127 at 2.7885 ms.
  This returns the sender to error active well before TEC reaches zero.

![TEC and REC evolution through Error Passive and Bus-Off recovery](../showcases/can/errorconfinement/doc/media/tec_error_state.png)

---

### 6.3 Mixed-Workload Coexistence & Non-Preemptive Blocking (`showcases/can/coexistence`)

The [coexistence study](../showcases/can/coexistence/doc/index.rst)
sends a high-priority control frame every 1 ms. A frame already on the wire
must finish before the next arbitration. The monitor's packet capture shows
how far each of 249 arrivals falls behind the 1 ms schedule anchored at the
first reception. This includes delays carried over from earlier commands.

![CanCoexistenceShowcase Qtenv topology](../showcases/can/coexistence/doc/media/topology.png)

| Configuration | Background traffic | Mean arrival delay | Maximum arrival delay |
|---|---|---:|---:|
| `ControlAlone` | None | 0 µs | 0 µs |
| `ControlWithIsoTpClassical` | 1,024 B via Classical CAN | 18.6 µs | 150 µs |
| `ControlWithIsoTpCanFd` | 1,024 B via CAN FD | 3.9 µs | 225 µs |
| `ControlWithCanXlBulk` | 2,048 B CAN XL frames | 647.4 µs | 1,786 µs |

CAN FD reduced the mean delay but increased the maximum compared with
Classical CAN. With CAN XL, some commands arrived more than one period
late despite having the highest priority.

![Control frame arrival delay on 0x080 across background workloads](../showcases/can/coexistence/doc/media/coexistence_blocking.png)

---

### 6.4 CAN XL Virtual Channels & Hardware Acceptance Filtering (`showcases/can/filtering`)

In the [filtering study](../showcases/can/filtering/doc/index.rst),
a central `gatewayEcu` transmits 190 frames (117,920 payload bytes) across three CAN XL virtual channels (`VCID 0x10`, `0x20`, `0x30`) and one legacy Classical CAN stream (`ID 0x110`). Each domain ECU configures `can[0].mac.acceptanceFilter` to discard unrelated traffic in the MAC before upper-layer dispatch.

![CanFilteringShowcase Qtenv topology](../showcases/can/filtering/doc/media/topology.png)

Compare `VirtualChannelFiltering` with `UnfilteredComparison`. Every
controller sees all 190 frames on the bus. The receive filter reduces
the work passed to applications. It leaves bus occupancy unchanged.

| ECU | `acceptanceFilter` Rule | MAC RX | App RX | MAC Dropped | App Payload |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `adasEcu` | `0x0/0x0@0x10/0xFF:0xA1000000/0xFF000000` | 190 | 50 | 140 (73.7%) | 25.0 KiB |
| `powertrainEcu` | `0x0/0x0@0x20/0xFF:0xB2000000/0xFF000000` | 190 | 40 | 150 (78.9%) | 10.0 KiB |
| `infotainmentEcu` | `0x0/0x0@0x30/0xFF:0xC3000000/0xFF000000` | 190 | 80 | 110 (57.9%) | 80.0 KiB |
| `legacyEcu` | `0x110/0x7FF` | 190 | 20 | 170 (**89.5%**) | **160 B** (99.86% cut) |

![Per-ECU frame isolation and payload reduction from hardware acceptance filtering](../showcases/can/filtering/doc/media/filtering_isolation.png)

---

### 6.5 Bit-Stuffing Sensitivity & Worst-Case Timing (`showcases/can/bitstuffing`)

The [bit stuffing study](../showcases/can/bitstuffing/doc/index.rst)
compares the time from the 1 ms release to the first recorded reception.
`CanPhy` inserts extra bits according to `stuffingMode`. With dynamic
stuffing, runs of equal bits require extra transitions.

| Format | `none` | `exact` (`0xAA`) | `exact` (`0x00`) | `worst-case` |
|---|---:|---:|---:|---:|
| Classical CAN (8 B) | 214 µs | 218 µs | 244 µs | 262 µs |
| CAN FD with BRS (64 B) | 325 µs | 329 µs | 380 µs | 397 µs |
| CAN XL (2,048 B) | 1,874 µs | 1,878 µs | 1,878 µs | 1,880 µs |

Compare the two exact columns to isolate the payload effect. Zeros added
26 µs for Classical CAN and 51 µs for FD. XL uses fixed stuffing in the
data phase, so the two patterns took equal time. The final column is a
model estimate for comparison.

**Why are consecutive Classical CAN receptions 222 µs apart when the first
one takes only 214 µs?** With `ClassicalNone`, the receive controller
accepts the frame at the end of the penultimate end-of-frame bit. One
bit still remains on the bus. At 500 kbit/s this adds 2 µs before the
three-bit intermission (6 µs). The next frame is already queued.

```mermaid
sequenceDiagram
    participant S as Sender
    participant B as CAN bus
    participant R as Receiver
    S->>B: 1.000 ms · release frame 1
    B->>R: 1.214 ms · frame 1 accepted
    Note over B: 2 µs final bit and 6 µs intermission
    S->>B: 1.222 ms · start queued frame 2
    B->>R: 1.436 ms · frame 2 accepted
```

![Bit-stuffing overhead and first reception times across CAN generations](../showcases/can/bitstuffing/doc/media/bitstuffing_overhead.png)

---

### 6.6 ISO-TP (ISO 15765-2) Diagnostics (`showcases/can/isotp`)

In the [diagnostic study](../showcases/can/isotp/doc/index.rst),
`diagTester` sends 256 bytes on identifier `0x7e0`. The engine controller's
`IsoTp` module returns Flow Control frames on `0x7e8`. It allows four
Consecutive Frames per block (`BS`) with a minimum 2 ms separation
(`STmin`). The bus monitor records each frame in a SocketCAN capture.

![CanIsoTpShowcase Qtenv topology](../showcases/can/isotp/doc/media/topology.png)

| Metric (256 B message, `BS = 4`, `STmin = 2 ms`) | Classical CAN (`txDl = 8 B`) | CAN FD + BRS (`txDl = 64 B`) | Improvement |
| :--- | :---: | :---: | :---: |
| First Frame (FF) | 1 (6 B data) | 1 (62 B data) | — |
| Consecutive Frames (CF) | 36 | 4 | **9.0× fewer** |
| Flow Control (FC) frames | 9 | 1 | **9.0× fewer** |
| Total CAN frames on wire | 46 | 6 | **7.7× fewer** |
| First to last capture timestamp | 78.272 ms | 7.216 ms | **10.8× shorter span** |

Read the capture timestamps relative to the first recorded frame. On
CAN FD, the first two Consecutive Frames completed at 0.449 and 2.780 ms.
Their 2.331 ms spacing includes the required gap and transmission time.
The span above excludes the time leading up to the first recorded frame.

![Diagnostic segmentation and capture times](../showcases/can/isotp/doc/media/isotp_comparison.png)

---

### 6.7 On-Demand RTR Polling & MAC One-Shot Mode (`showcases/can/rtroneshot`)

In the [polling study](../showcases/can/rtroneshot/doc/index.rst),
`CanApp` requests each reading with a Remote Transmission Request (RTR).
The monitor sees nine requests and nine replies in 100 ms. Periodic
streaming delivers 99 readings in the same time. The 100th release is at
the run boundary. Compare the number of readings as well as the frame count.

In `NormalRetryMode` and `OneShotMode`, the sensor MAC loses 50 bids and
starts 100 transmissions in each run. A lost bid allows another attempt in
both modes. One-shot mode limits retries after a transmission error, and
neither run injects such an error.

![Completed frames and arbitration losses](../showcases/can/rtroneshot/doc/media/rtr_oneshot.png)

---

## 7. Verification & Current Scope Notes

The example measurements describe the supplied workloads. The following
references cover the separate protocol and module checks.

The [protocol checks](../tests/protocol/can/) cover selected Classical
CAN, FD, XL and error confinement behavior. The [lifecycle](../tests/module/can_lifecycle.test)
and [SocketCAN capture](../tests/module/can_pcap_socketcan.test) checks
exercise the corresponding modules.

Keep three limits in mind when reading [the model reference](project/design/can-anatomy.md).

1. `CanTag.msg` declares `CanErrorInd`. To observe the current controller
   state and counters, use `canErrorStateChanged`, `canTecChanged` and
   `canRecChanged`.
2. `CanMac` controls withdrawal and rejoining. `CanPhy` and `CanBus`
   have no direct `ILifecycle` implementation.
3. SocketCAN captures omit wire CRCs. The packet header retains zero in
   `headerCrc` and `crc`. In exact timing mode, `CanBitTiming` computes
   checksum bits while building the encoded bitstream.
