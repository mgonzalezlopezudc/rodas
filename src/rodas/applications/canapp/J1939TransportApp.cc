// SPDX-License-Identifier: LGPL-3.0-or-later
#include <algorithm>
#include <iomanip>
#include <sstream>
#include <vector>

#include "inet/applications/base/ApplicationBase.h"
#include "inet/common/IProtocolRegistrationListener.h"
#include "inet/common/ModuleAccess.h"
#include "inet/common/ProtocolTag_m.h"
#include "inet/common/packet/Packet.h"
#include "inet/common/packet/chunk/BytesChunk.h"
#include "inet/linklayer/common/InterfaceTag_m.h"
#include "inet/networklayer/common/NetworkInterface.h"
#include "inet/networklayer/contract/IInterfaceTable.h"
#include "rodas/linklayer/can/common/CanProtocol.h"
#include "rodas/linklayer/can/common/CanTag_m.h"
#include "rodas/applications/canapp/Dm1Codec.h"

namespace inet::can {

// A single static address pair permits only one active record. TP.DT
// identifies the pair but does not carry the parameter group number.
class J1939TransportApp : public ApplicationBase, public cListener
{
    using Bytes = std::vector<uint8_t>;
    enum Control { RTS = 0x10, CTS = 0x11, EOM = 0x13, BAM = 0x20, ABORT = 0xff };
    enum State { IDLE, WAIT_CTS, SEND_DATA, WAIT_EOM, RECEIVE_DATA, FINISHED };
    static constexpr uint32_t CM = 0x18ec0000, DT = 0x18eb0000;
    State state = IDLE;
    int source, destination, pgn, blockSize, interfaceId;
    bool sender;
    int length = 0, packets = 0, next = 1, lastGranted = 0, grantLimit = 0;
    Bytes record, applicationBytes, alternativeBytes;
    bool alternate = false;
    simtime_t repeatInterval;
    cMessage *release = nullptr, *timeout = nullptr, *claimEvent = nullptr, *disconnectEvent = nullptr, *reconnectEvent = nullptr;
    uint64_t dynamicName = 0;
    bool dynamicOnline = true;
    intval_t pending = -1;
    simsignal_t confirmed;

    void reportDm1(const Bytes& bytes)
    {
        if (bytes.size() < 6 || (bytes.size() - 2) % 4)
            throw cRuntimeError("Invalid DM1 application record length");
        std::ostringstream result;
        result << "DM1 lamps=" << unsigned(bytes[0]) << "," << unsigned(bytes[1]);
        for (size_t i = 2; i < bytes.size(); i += 4) {
            if (bytes[i + 3] & 0x80) throw cRuntimeError("Legacy DM1 SPN conversion is not supported");
            unsigned spn = bytes[i] | (unsigned(bytes[i + 1]) << 8) | (unsigned(bytes[i + 2] >> 5) << 16);
            result << " dtc=" << spn << ":" << unsigned(bytes[i + 2] & 31) << ":" << unsigned(bytes[i + 3] & 127);
        }
        EV_INFO << result.str() << endl;
    }

    bool broadcast() const { return destination == 255; }

    uint32_t identifier(uint32_t type, bool reverse) const
    {
        return type | (reverse ? (source << 8) | destination : (destination << 8) | source);
    }

    void initialize(int stage) override
    {
        ApplicationBase::initialize(stage);
        if (stage == INITSTAGE_LOCAL) {
            sender = par("sender");
            int limit = par("receiveLimit");
            if (limit < 0 || limit > 1785)
                throw cRuntimeError("J1939 receiveLimit must be in 0..1785 bytes");
            source = par("sourceAddress");
            destination = par("destinationAddress");
            pgn = par("pgn");
            blockSize = par("blockSize");
            length = par("payloadLength");
            repeatInterval = par("repeatInterval");
            std::string hex = par("payloadHex").stdstringValue();
            if (hex.size() % 2 != 0 || hex.find_first_not_of("0123456789abcdefABCDEF") != std::string::npos)
                throw cRuntimeError("payloadHex must contain pairs of hexadecimal digits");
            for (size_t i = 0; i < hex.size(); i += 2)
                applicationBytes.push_back(static_cast<uint8_t>(std::stoul(hex.substr(i, 2), nullptr, 16)));
            std::string second = par("alternatePayloadHex").stdstringValue();
            if (second.size() % 2 != 0 || second.find_first_not_of("0123456789abcdefABCDEF") != std::string::npos)
                throw cRuntimeError("alternatePayloadHex must contain pairs of hexadecimal digits");
            for (size_t i = 0; i < second.size(); i += 2)
                alternativeBytes.push_back(static_cast<uint8_t>(std::stoul(second.substr(i, 2), nullptr, 16)));
            std::string dm1 = par("dm1Codes").stdstringValue();
            std::string dm1Alternate = par("dm1AlternateCodes").stdstringValue();
            if (!dm1.empty()) {
                if (pgn != 0xfeca || !applicationBytes.empty() || !alternativeBytes.empty())
                    throw cRuntimeError("DM1 encoder requires PGN 0xfeca and no raw payload");
                applicationBytes = encodeDm1(dm1);
                if (!dm1Alternate.empty()) alternativeBytes = encodeDm1(dm1Alternate);
            }
            else if (!dm1Alternate.empty())
                throw cRuntimeError("Alternate DM1 requires initial codes");
            if (!alternativeBytes.empty() && (applicationBytes.empty() || alternativeBytes.size() != applicationBytes.size()))
                throw cRuntimeError("alternate payload requires equal-sized initial application bytes");
            if (sender && !applicationBytes.empty())
                length = applicationBytes.size();
            if (source < 0 || source >= 254 || destination < 0 || destination > 255 ||
                destination == 254 || destination == source || pgn < 0 || pgn > 0x3ffff ||
                ((pgn & 0xff00) < 0xf000 && (pgn & 0xff)) ||
                ((pgn & 0xff00) >= 0xf000 && destination != 255) || pgn == 0xec00 || pgn == 0xeb00 ||
                blockSize < 1 || blockSize > 255 || (sender && (length < 9 || length > 1785)) ||
                par("startTime").doubleValue() < 0 || par("broadcastGap").doubleValue() < 0 ||
                par("inactivityTimeout").doubleValue() <= 0 || repeatInterval < SIMTIME_ZERO)
                throw cRuntimeError("Invalid J1939 transport parameters");
            release = new cMessage("release");
            timeout = new cMessage("inactivity");
            timeout->setSchedulingPriority(1);
            dynamicName = std::stoull(par("dynamicName").stdstringValue(), nullptr, 0);
            if (dynamicName && (!broadcast() || par("reconnectAddress").intValue() < 0 || par("reconnectAddress").intValue() >= 254))
                throw cRuntimeError("Dynamic experiment requires broadcast and a valid reconnect address");
            claimEvent = new cMessage("claim"); disconnectEvent = new cMessage("disconnect"); reconnectEvent = new cMessage("reconnect");
            confirmed = registerSignal("canTransmissionConfirmed");
            getParentModule()->subscribe(confirmed, this);
        }
        else if (stage == INITSTAGE_APPLICATION_LAYER) {
            auto interfaces = getModuleFromPar<IInterfaceTable>(par("interfaceTableModule"), this);
            interfaceId = interfaces->getInterface(0)->getInterfaceId();
            registerProtocol(can::protocol, gate("socketOut"), gate("socketIn"));
        }
    }

    void handleStartOperation(LifecycleOperation *) override
    {
        state = IDLE;
        next = 1;
        record.clear();
        if (sender) {
            scheduleAt(std::max(simTime(), simtime_t(par("startTime"))), release);
            if (dynamicName) {
                scheduleAt(simTime(), claimEvent);
                simtime_t offline = par("disconnectAt"), reconnect = par("reconnectAt");
                if (offline >= simTime()) scheduleAt(offline, disconnectEvent);
                if (reconnect >= simTime()) scheduleAt(reconnect, reconnectEvent);
            }
        }
    }

    void stop()
    {
        cancelEvent(release);
        cancelEvent(timeout);
        pending = -1;
        state = FINISHED;
    }

    void handleStopOperation(LifecycleOperation *) override { stop(); cancelEvent(claimEvent); cancelEvent(disconnectEvent); cancelEvent(reconnectEvent); }
    void handleCrashOperation(LifecycleOperation *) override { stop(); cancelEvent(claimEvent); cancelEvent(disconnectEvent); cancelEvent(reconnectEvent); }

    void resetForNext()
    {
        cancelEvent(release);
        cancelEvent(timeout);
        pending = -1;
        state = IDLE;
        next = 1;
        lastGranted = 0;
        record.clear();
        if (sender) {
            alternate = !alternate;
            scheduleAt(simTime() + repeatInterval, release);
        }
    }

    void fail(const char *reason)
    {
        EV_INFO << "J1939 transfer failed: " << reason << endl;
        stop();
        emit(registerSignal("transferFailed"), 1L);
    }

    void complete()
    {
        stop();
        emit(registerSignal("transferComplete"), long(length));
        if (repeatInterval > SIMTIME_ZERO) resetForNext();
    }

    void transmit(uint32_t type, const Bytes& data)
    {
        auto packet = new Packet(type == CM ? "TP.CM" : "TP.DT", makeShared<BytesChunk>(data));
        auto req = packet->addTag<CanReq>();
        req->setFrameFormat(CAN_CEFF);
        req->setCanId(identifier(type, !sender));
        req->setDlc(8);
        auto dispatch = packet->addTag<DispatchProtocolReq>();
        dispatch->setProtocol(&can::protocol);
        dispatch->setServicePrimitive(SP_REQUEST);
        packet->addTag<PacketProtocolTag>()->setProtocol(&can::protocol);
        packet->addTag<InterfaceReq>()->setInterfaceId(interfaceId);
        pending = packet->getTreeId();
        rescheduleAfter(par("inactivityTimeout"), timeout);
        send(packet, "socketOut");
    }

    void abortSession(int reason, const char *description)
    {
        fail(description);
        if (!broadcast() && par("connectionAbort").boolValue()) {
            // Terminal control only. A late confirmation must not restart this record.
            transmit(CM, {ABORT, uint8_t(reason), 0xff, 0xff, 0xff,
                          uint8_t(pgn), uint8_t(pgn >> 8), uint8_t(pgn >> 16)});
            stop();
        }
    }

    void control(Control kind)
    {
        Bytes data = {uint8_t(kind), uint8_t(length), uint8_t(length >> 8), uint8_t(packets),
                      0xff, uint8_t(pgn), uint8_t(pgn >> 8), uint8_t(pgn >> 16)};
        if (kind == RTS)
            data[4] = grantLimit;
        if (kind == CTS) {
            lastGranted = std::min(packets, next + grantLimit - 1);
            data[1] = lastGranted - next + 1;
            data[2] = next;
            data[3] = 0xff;
        }
        transmit(CM, data);
    }

    void sendNext()
    {
        if (state == IDLE) {
            packets = (length + 6) / 7;
            grantLimit = std::min(blockSize, packets);
            state = broadcast() ? SEND_DATA : WAIT_CTS;
            lastGranted = broadcast() ? packets : 0;
            control(broadcast() ? BAM : RTS);
        }
        else {
            Bytes data(8, 0xff);
            data[0] = next;
            int offset = (next - 1) * 7;
            for (int i = 0; i < 7 && offset + i < length; ++i)
                data[1 + i] = applicationBytes.empty() ? uint8_t(offset + i) : (alternate && !alternativeBytes.empty() ? alternativeBytes[offset + i] : applicationBytes[offset + i]);
            ++next;
            transmit(DT, data);
        }
    }

    void receiveSignal(cComponent *, simsignal_t signal, intval_t tree, cObject *) override
    {
        if (signal != confirmed || pending == -1 || tree != pending)
            return;
        Enter_Method_Silent();
        pending = -1;
        if (state == FINISHED) {
            cancelEvent(timeout);
            if (repeatInterval > SIMTIME_ZERO) resetForNext();
            return;
        }
        rescheduleAfter(par("inactivityTimeout"), timeout);
        if (state == SEND_DATA) {
            if (next <= lastGranted)
                scheduleAfter(broadcast() ? simtime_t(par("broadcastGap")) : SIMTIME_ZERO, release);
            else if (next <= packets)
                state = WAIT_CTS;
            else if (broadcast())
                complete();
            else
                state = WAIT_EOM;
        }
    }

    void receiveControl(const Bytes& data)
    {
        if ((data[5] | (data[6] << 8) | (data[7] << 16)) != pgn)
            return;
        if (data[0] == ABORT && par("connectionAbort").boolValue()) {
            if (!broadcast() && state != IDLE) {
                emit(registerSignal("peerAbort"), long(data[1]));
                fail("peer abort");
            }
            return; // Never answer an abort with another abort.
        }
        int size = data[1] | (data[2] << 8);
        if (!sender && state == IDLE) {
            if (data[0] != (broadcast() ? BAM : RTS))
                return;
            if (size < 9 || size > 1785 || data[3] != (size + 6) / 7 ||
                (broadcast() ? data[4] != 255 : data[4] == 0))
                return abortSession(5, "invalid announcement");
            if (!broadcast() && size > par("receiveLimit").intValue())
                return abortSession(2, "record exceeds receive limit");
            length = size;
            packets = data[3];
            grantLimit = std::min<int>(blockSize, data[4]);
            state = RECEIVE_DATA;
            if (broadcast())
                scheduleAfter(par("inactivityTimeout"), timeout);
            else
                control(CTS);
        }
        else if (state == WAIT_CTS && data[0] == CTS && pending == -1) {
            if (!data[1] || data[1] > grantLimit || data[2] != next ||
                next + data[1] - 1 > packets || data[3] != 255 || data[4] != 255)
                return fail("invalid grant");
            lastGranted = next + data[1] - 1;
            state = SEND_DATA;
            scheduleAt(simTime(), release);
        }
        else if (state == WAIT_EOM && data[0] == EOM) {
            if (size != length || data[3] != packets || data[4] != 255)
                return fail("invalid acknowledgement");
            complete();
        }
        else if (state != IDLE)
            fail("unexpected control");
    }

    void receiveData(const Bytes& data)
    {
        if (state != RECEIVE_DATA)
            return;
        if (pending != -1 || data[0] != next)
            return abortSession(7, "unexpected data packet");
        int count = std::min(7, length - int(record.size()));
        record.insert(record.end(), data.begin() + 1, data.begin() + 1 + count);
        ++next;
        if (next > packets) {
            stop();
            std::ostringstream bytes;
            for (auto byte : record)
                bytes << std::hex << std::setfill('0') << std::setw(2) << int(byte);
            EV_INFO << "J1939 reassembled " << bytes.str() << endl;
            if (pgn == 0xfeca && par("decodeDm1").boolValue()) reportDm1(record);
            emit(registerSignal("reassembled"), long(record.size()));
            if (!broadcast())
                control(EOM);
            else if (repeatInterval > SIMTIME_ZERO)
                resetForNext();
        }
        else if (!broadcast() && next > lastGranted)
            control(CTS);
        else
            rescheduleAfter(par("inactivityTimeout"), timeout);
    }

    void claim()
    {
        Bytes bytes(8);
        for (int i = 0; i < 8; ++i) bytes[i] = (dynamicName >> (8 * i)) & 0xff;
        auto packet = new Packet("addressClaim", makeShared<BytesChunk>(bytes));
        auto req = packet->addTag<CanReq>();
        req->setFrameFormat(CAN_CEFF); req->setCanId(0x18eeff00 | source); req->setDlc(8);
        auto dispatch = packet->addTag<DispatchProtocolReq>(); dispatch->setProtocol(&can::protocol); dispatch->setServicePrimitive(SP_REQUEST);
        packet->addTag<PacketProtocolTag>()->setProtocol(&can::protocol);
        packet->addTag<InterfaceReq>()->setInterfaceId(interfaceId);
        emit(registerSignal("dynamicAddress"), long(source));
        send(packet, "socketOut");
    }

    void handleMessageWhenUp(cMessage *msg) override
    {
        if (msg == claimEvent) { claim(); return; }
        if (msg == disconnectEvent) {
            if (pending != -1) throw cRuntimeError("Cannot interrupt while a TP frame is queued or in flight");
            dynamicOnline = false;
            if (state != IDLE && state != FINISHED) fail("logical disconnect"); else stop();
            return;
        }
        if (msg == reconnectEvent) {
            dynamicOnline = true; source = par("reconnectAddress");
            claim(); state = IDLE; next = 1; record.clear();
            scheduleAt(simTime() + simtime_t(par("reconnectWait")), release);
            return;
        }
        if (msg == release)
            return sendNext();
        if (msg == timeout)
            return state == FINISHED ? fail("inactivity") : abortSession(3, "inactivity");
        auto packet = check_and_cast<Packet *>(msg);
        auto ind = packet->findTag<CanInd>();
        if (dynamicName && ind && ind->getFrameFormat() == CAN_CEFF && packet->getDataLength() == B(8) &&
            (ind->getCanId() & 0x03ffff00) == 0x00eeff00) {
            auto bytes = packet->peekDataAsBytes()->getBytes();
            uint64_t other = 0;
            for (int i = 0; i < 8; ++i) other |= uint64_t(bytes[i]) << (8 * i);
            int claimed = ind->getCanId() & 0xff;
            if (sender && dynamicOnline && other != dynamicName && claimed == source) {
                if (other < dynamicName) {
                    if (pending != -1) throw cRuntimeError("Cannot reassign while a TP frame is queued or in flight");
                    if (state != IDLE && state != FINISHED) fail("source address conflict");
                    source = par("alternateAddress"); claim();
                }
                else claim();
            }
            else if (!sender && other == dynamicName) {
                if (state == RECEIVE_DATA) fail("source address claim invalidated record");
                cancelEvent(timeout); source = claimed; state = IDLE; next = 1; record.clear();
                emit(registerSignal("dynamicAddress"), long(source));
            }
        }
        if (dynamicOnline && state != FINISHED && ind && ind->getFrameFormat() == CAN_CEFF && !ind->getRtr() &&
            packet->getDataLength() == B(8)) {
            if (ind->getCanId() == identifier(CM, sender))
                receiveControl(packet->peekDataAsBytes()->getBytes());
            else if (!sender && ind->getCanId() == identifier(DT, false))
                receiveData(packet->peekDataAsBytes()->getBytes());
        }
        delete packet;
    }

  public:
    ~J1939TransportApp() override
    {
        cancelAndDelete(release);
        cancelAndDelete(timeout); cancelAndDelete(claimEvent); cancelAndDelete(disconnectEvent); cancelAndDelete(reconnectEvent);
    }
};

Define_Module(J1939TransportApp);

} // namespace inet::can
