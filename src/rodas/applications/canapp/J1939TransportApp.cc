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

namespace inet::can {

// A single static address pair permits only one active record. TP.DT
// identifies the pair but does not carry the parameter group number.
class J1939TransportApp : public ApplicationBase, public cListener
{
    using Bytes = std::vector<uint8_t>;
    enum Control { RTS = 0x10, CTS = 0x11, EOM = 0x13, BAM = 0x20 };
    enum State { IDLE, WAIT_CTS, SEND_DATA, WAIT_EOM, RECEIVE_DATA, FINISHED };
    static constexpr uint32_t CM = 0x18ec0000, DT = 0x18eb0000;
    State state = IDLE;
    int source, destination, pgn, blockSize, interfaceId;
    bool sender;
    int length = 0, packets = 0, next = 1, lastGranted = 0, grantLimit = 0;
    Bytes record;
    cMessage *release = nullptr, *timeout = nullptr;
    intval_t pending = -1;
    simsignal_t confirmed;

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
            source = par("sourceAddress");
            destination = par("destinationAddress");
            pgn = par("pgn");
            blockSize = par("blockSize");
            length = par("payloadLength");
            if (source < 0 || source >= 254 || destination < 0 || destination > 255 ||
                destination == 254 || destination == source || pgn < 0 || pgn > 0x3ffff ||
                (pgn & 0xff) || (pgn & 0xff00) >= 0xf000 || pgn == 0xec00 || pgn == 0xeb00 ||
                blockSize < 1 || blockSize > 255 || (sender && (length < 9 || length > 1785)) ||
                par("startTime").doubleValue() < 0 || par("broadcastGap").doubleValue() < 0 ||
                par("inactivityTimeout").doubleValue() <= 0)
                throw cRuntimeError("Invalid J1939 transport parameters");
            release = new cMessage("release");
            timeout = new cMessage("inactivity");
            timeout->setSchedulingPriority(1);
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
        if (sender)
            scheduleAt(std::max(simTime(), simtime_t(par("startTime"))), release);
    }

    void stop()
    {
        cancelEvent(release);
        cancelEvent(timeout);
        pending = -1;
        state = FINISHED;
    }

    void handleStopOperation(LifecycleOperation *) override { stop(); }
    void handleCrashOperation(LifecycleOperation *) override { stop(); }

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
                data[1 + i] = uint8_t(offset + i);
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
        int size = data[1] | (data[2] << 8);
        if (!sender && state == IDLE) {
            if (data[0] != (broadcast() ? BAM : RTS))
                return;
            if (size < 9 || size > 1785 || data[3] != (size + 6) / 7 ||
                (broadcast() ? data[4] != 255 : data[4] == 0))
                return fail("invalid announcement");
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
            return fail("unexpected data packet");
        int count = std::min(7, length - int(record.size()));
        record.insert(record.end(), data.begin() + 1, data.begin() + 1 + count);
        ++next;
        if (next > packets) {
            stop();
            std::ostringstream bytes;
            for (auto byte : record)
                bytes << std::hex << std::setfill('0') << std::setw(2) << int(byte);
            EV_INFO << "J1939 reassembled " << bytes.str() << endl;
            emit(registerSignal("reassembled"), long(record.size()));
            if (!broadcast())
                control(EOM);
        }
        else if (!broadcast() && next > lastGranted)
            control(CTS);
        else
            rescheduleAfter(par("inactivityTimeout"), timeout);
    }

    void handleMessageWhenUp(cMessage *msg) override
    {
        if (msg == release)
            return sendNext();
        if (msg == timeout)
            return fail("inactivity");
        auto packet = check_and_cast<Packet *>(msg);
        auto ind = packet->findTag<CanInd>();
        if (state != FINISHED && ind && ind->getFrameFormat() == CAN_CEFF && !ind->getRtr() &&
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
        cancelAndDelete(timeout);
    }
};

Define_Module(J1939TransportApp);

} // namespace inet::can
